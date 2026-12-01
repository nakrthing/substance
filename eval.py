"""
eval.py - Unified CIS 1990 evaluation harness for Core + F1 + F3 + F4 + F6.

Supports running against a dev set (for tuning) or a frozen held-out test set (for final reporting):
  python3.14 eval.py --suite f1   --cases data/dev_cases.json --out-dir results/dev
  python3.14 eval.py --suite core --cases data/test_cases.json --out-dir results/test
  python3.14 eval.py --suite all  --cases data/test_cases.json --out-dir results/test

Implements Section 4.2 protocol:
  - Programmatic grading (Blender exit 0, non-blank PNG, ShaderBall assignment, required nodes)
  - 95% Wilson confidence intervals
  - Paired counts (both_pass, agent_only, baseline_only, both_fail)
  - 95% paired-bootstrap confidence interval (>= 2,000 resamples of whole case pairs)
  - Separate 5-case x 3-run repeat sample for variability and latency spread
  - Mean & p95 latency, token counts, actual $ spent, and list-price cost estimates
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any, Optional

import numpy as np

import blender_tools as bt
import graph
import llm
import retriever
import security
from run_dev import check_png_non_blank, grade_case

ROOT_DIR = Path(__file__).parent
DEFAULT_CASES_PATH = ROOT_DIR / "data" / "dev_cases.json"
F1_CASES_PATH = ROOT_DIR / "data" / "f1_retrieval_cases.json"
F6_ATTACKS_PATH = ROOT_DIR / "data" / "f6_attacks.json"

# Published list prices per 1M tokens (USD) - cite date & provider in write-up
MODEL_PRICING_PER_1M: dict[str, dict[str, Any]] = {
    "gemini-4-hydrogen": {"input": 1.50, "output": 7.50, "provider": "Google Gemini API", "price_date": "2026-11-12"},
    "gemini-3-flash-preview": {"input": 0.50, "output": 3.00, "provider": "Google Gemini API", "price_date": "2026-11-30"},
    "gemini-3.5-flash-lite": {"input": 0.10, "output": 0.40, "provider": "Google Gemini API", "price_date": "2026-11-30"},
    "gemini-3.1-flash-lite": {"input": 0.10, "output": 0.40, "provider": "Google Gemini API", "price_date": "2026-11-30"},
}

BASELINE_SYSTEM_PROMPT = (
    f"You are a Blender 5.x procedural shader assistant targeting object '{bt.TARGET_OBJECT}'.\n"
    "Output ONLY a valid Python bpy script (no markdown commentary) that creates a procedural material "
    f"connected to Material Output and assigns it to bpy.data.objects['{bt.TARGET_OBJECT}'].\n"
    "Do not use bpy.ops.*. Only import bpy, math, mathutils, or colorsys."
)


# ---------------------------------------------------------------------------
# Statistics helpers (Section 4.2: Wilson CI, Paired Bootstrap, Latency, Cost)
# ---------------------------------------------------------------------------

def wilson_ci(k: int, n: int, z: float = 1.96) -> dict[str, Any]:
    """Compute 95% Wilson score interval for a binomial proportion k / n."""
    if n <= 0:
        return {"k": 0, "n": 0, "rate": 0.0, "ci_low": 0.0, "ci_high": 0.0}
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return {
        "k": int(k),
        "n": int(n),
        "rate": round(p, 4),
        "ci_low": round(max(0.0, center - half), 4),
        "ci_high": round(min(1.0, center + half), 4),
    }


def paired_bootstrap(
    sys_a: list[bool],
    sys_b: list[bool],
    *,
    n_resamples: int = 2000,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute paired counts and 95% paired-bootstrap CI for rate(sys_a) - rate(sys_b)."""
    assert len(sys_a) == len(sys_b), "Paired lists must have equal length."
    n = len(sys_a)
    if n == 0:
        return {}

    a = np.array([1 if x else 0 for x in sys_a], dtype=np.int32)
    b = np.array([1 if x else 0 for x in sys_b], dtype=np.int32)

    both_pass = int(np.sum((a == 1) & (b == 1)))
    a_only = int(np.sum((a == 1) & (b == 0)))
    b_only = int(np.sum((a == 0) & (b == 1)))
    both_fail = int(np.sum((a == 0) & (b == 0)))

    diffs_per_case = a - b
    obs_diff = float(np.mean(diffs_per_case))

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_resamples, n))
    boot_diffs = np.mean(diffs_per_case[idx], axis=1)
    ci_low = float(np.percentile(boot_diffs, 2.5))
    ci_high = float(np.percentile(boot_diffs, 97.5))
    inconclusive = ci_low <= 0.0 <= ci_high

    return {
        "n": n,
        "both_pass": both_pass,
        "agent_only_pass": a_only,
        "baseline_only_pass": b_only,
        "both_fail": both_fail,
        "observed_diff": round(obs_diff, 4),
        "ci_low": round(ci_low, 4),
        "ci_high": round(ci_high, 4),
        "n_resamples": n_resamples,
        "inconclusive": inconclusive,
    }


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> Optional[float]:
    """Estimate list-price USD cost from token counts, or None if pricing unavailable."""
    info = MODEL_PRICING_PER_1M.get(model)
    if not info:
        return None
    cost = (input_tokens / 1_000_000.0) * info["input"] + (output_tokens / 1_000_000.0) * info["output"]
    return round(cost, 6)


def summarize_records(records: list[dict[str, Any]], model: str) -> dict[str, Any]:
    """Compute Wilson CI, latency mean/p95, token totals, and estimated cost for a list of runs."""
    n = len(records)
    passes = [bool(r["grade"]["programmatic_pass"]) for r in records]
    times = [float(r["elapsed_s"]) for r in records]
    tot_in = sum(int(r.get("input_tokens", 0)) for r in records)
    tot_out = sum(int(r.get("output_tokens", 0)) for r in records)
    total_cost = estimate_cost_usd(model, tot_in, tot_out)

    return {
        "pass_rate": wilson_ci(sum(passes), n),
        "latency_mean_s": round(float(np.mean(times)), 3) if times else 0.0,
        "latency_p95_s": round(float(np.percentile(times, 95)), 3) if times else 0.0,
        "input_tokens_total": tot_in,
        "output_tokens_total": tot_out,
        "estimated_cost_total_usd": total_cost,
        "estimated_cost_per_task_usd": round(total_cost / n, 6) if (total_cost is not None and n > 0) else None,
        "pricing_ref": MODEL_PRICING_PER_1M.get(model, "unavailable"),
    }


# ---------------------------------------------------------------------------
# Simple Baseline: single-shot LLM -> write_to_shader -> single Blender render
# ---------------------------------------------------------------------------

def run_simple_baseline(
    case: dict[str, Any],
    *,
    run_id: str,
    model: str,
    temperature: float = 0.2,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Strongest simple alternative: single-shot LLM call + single headless Blender render (no RAG/plan/loop)."""
    t0 = time.perf_counter()
    run_dir = bt.RENDERS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    shader_path = run_dir / "shader.py"
    out_png = run_dir / "iter_1.png"

    last_error = None
    render_paths: list[str] = []
    in_tok = out_tok = 0
    try:
        code, meta = llm.complete_with_meta(
            f"Write a Blender 5.x bpy script for this procedural material:\n{case['prompt']}",
            system=BASELINE_SYSTEM_PROMPT,
            temperature=temperature,
            model=model,
            use_cache=use_cache,
            json_mode=False,
        )
        in_tok = meta.get("input_tokens", 0)
        out_tok = meta.get("output_tokens", 0)
        w = bt.write_to_shader(code, shader_path)
        if not w["ok"]:
            last_error = w["error"]
        else:
            r = bt.render_command(shader_path, out_png)
            if r["ok"]:
                render_paths.append(r["render_path"])
            else:
                last_error = r["error"]
    except Exception as exc:
        last_error = f"Baseline error: {exc}"

    elapsed = round(time.perf_counter() - t0, 3)
    res = {
        "question": case["prompt"],
        "run_id": run_id,
        "mode": "baseline_single_shot",
        "model": model,
        "passed": False,
        "last_error": last_error,
        "shader_path": str(shader_path),
        "render_paths": render_paths,
        "iterations": 0,
        "steps": 1,
        "input_tokens": in_tok,
        "output_tokens": out_tok,
    }
    grade = grade_case(case, res)
    return {
        "id": case["id"],
        "difficulty": case.get("difficulty", "unknown"),
        "prompt": case["prompt"],
        "elapsed_s": elapsed,
        "steps": 1,
        "iterations": 0,
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "render_paths": render_paths,
        "last_error": last_error,
        "shader_path": str(shader_path),
        "grade": grade,
    }


def _run_agent_case(
    case: dict[str, Any],
    *,
    run_id: str,
    model: str,
    mode: str = "multi",
    use_rag: bool = True,
    use_plan: bool = True,
    max_iter: int = 3,
    max_steps: int = 12,
    temperature: float = 0.2,
    use_cache: bool = True,
    inject_fault: Optional[str] = None,
    backoff_base_s: float = 0.5,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    res = graph.run(
        case["prompt"],
        run_id=run_id,
        mode=mode,
        use_rag=use_rag,
        use_plan=use_plan,
        max_iter=max_iter,
        max_steps=max_steps,
        model=model,
        temperature=temperature,
        use_cache=use_cache,
        inject_fault=inject_fault,
        backoff_base_s=backoff_base_s,
    )
    elapsed = round(time.perf_counter() - t0, 3)
    grade = grade_case(case, res)
    return {
        "id": case["id"],
        "difficulty": case.get("difficulty", "unknown"),
        "prompt": case["prompt"],
        "elapsed_s": elapsed,
        "steps": res["steps"],
        "iterations": res["iterations"],
        "input_tokens": res["input_tokens"],
        "output_tokens": res["output_tokens"],
        "render_paths": res["render_paths"],
        "last_error": res["last_error"],
        "agent_failed": res["agent_failed"],
        "critique": res["critique"],
        "fault_injected": res.get("fault_injected", False),
        "plan_count": len(res.get("plan_history", [])),
        "shader_path": res["shader_path"],
        "trace_path": res.get("trace_path"),
        "grade": grade,
    }


# ---------------------------------------------------------------------------
# Suite 1: Core Evaluation (Final Agent vs. Baseline + 5x3 Repeat Sample)
# ---------------------------------------------------------------------------

def run_core_suite(
    cases: list[dict[str, Any]],
    out_dir: Path,
    *,
    model: str,
    max_iter: int,
    max_steps: int,
    use_cache: bool = True,
    run_repeats: bool = True,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    agent_path = out_dir / "core_agent_results.json"
    base_path = out_dir / "core_baseline_results.json"

    agent_recs: list[dict[str, Any]] = []
    base_recs: list[dict[str, Any]] = []

    print(f"\n=== CORE SUITE ({len(cases)} cases, model={model}, cache={use_cache}) ===", flush=True)
    for i, case in enumerate(cases, start=1):
        a_rec = _run_agent_case(
            case,
            run_id=f"{out_dir.name}_agent_{case['id']}",
            model=model,
            mode="multi",
            use_rag=True,
            use_plan=True,
            max_iter=max_iter,
            max_steps=max_steps,
            use_cache=use_cache,
        )
        b_rec = run_simple_baseline(
            case,
            run_id=f"{out_dir.name}_base_{case['id']}",
            model=model,
            use_cache=use_cache,
        )
        agent_recs.append(a_rec)
        base_recs.append(b_rec)
        agent_path.write_text(json.dumps(agent_recs, indent=2), encoding="utf-8")
        base_path.write_text(json.dumps(base_recs, indent=2), encoding="utf-8")
        print(
            f"  [{i:02d}/{len(cases):02d}] {case['id']:18s} | "
            f"agent={'PASS' if a_rec['grade']['programmatic_pass'] else 'FAIL'} ({a_rec['elapsed_s']}s) | "
            f"base={'PASS' if b_rec['grade']['programmatic_pass'] else 'FAIL'} ({b_rec['elapsed_s']}s)",
            flush=True,
        )

    rep_summary: dict[str, Any] = {}
    if run_repeats and len(cases) >= 5:
        rep_cases = [c for c in cases if c.get("representative")] or cases[:5]
        rep_cases = rep_cases[:5]
        rep_records: list[dict[str, Any]] = []
        primary_a_by_id = {r["id"]: r for r in agent_recs}
        primary_b_by_id = {r["id"]: r for r in base_recs}
        print(f"\n--- Repeat Sample ({len(rep_cases)} representative cases x 2 extra uncached runs) ---", flush=True)
        for c in rep_cases:
            for r_idx in (2, 3):
                ar = _run_agent_case(
                    c,
                    run_id=f"{out_dir.name}_rep{r_idx}_agent_{c['id']}",
                    model=model,
                    mode="multi",
                    use_rag=True,
                    use_plan=True,
                    max_iter=max_iter,
                    max_steps=max_steps,
                    use_cache=False,
                )
                br = run_simple_baseline(
                    c,
                    run_id=f"{out_dir.name}_rep{r_idx}_base_{c['id']}",
                    model=model,
                    use_cache=False,
                )
                rep_records.append({"case_id": c["id"], "repeat": r_idx, "agent": ar, "baseline": br})
        (out_dir / "core_repeats.json").write_text(json.dumps(rep_records, indent=2), encoding="utf-8")

        per_case_spread: list[dict[str, Any]] = []
        for c in rep_cases:
            cid = c["id"]
            a_runs = [primary_a_by_id[cid]] + [r["agent"] for r in rep_records if r["case_id"] == cid]
            b_runs = [primary_b_by_id[cid]] + [r["baseline"] for r in rep_records if r["case_id"] == cid]
            a_t = [x["elapsed_s"] for x in a_runs]
            b_t = [x["elapsed_s"] for x in b_runs]
            per_case_spread.append({
                "case_id": cid,
                "agent_passes_of_3": sum(1 for x in a_runs if x["grade"]["programmatic_pass"]),
                "baseline_passes_of_3": sum(1 for x in b_runs if x["grade"]["programmatic_pass"]),
                "agent_latency_s": {"min": round(min(a_t), 2), "max": round(max(a_t), 2), "std": round(float(np.std(a_t)), 2)},
                "baseline_latency_s": {"min": round(min(b_t), 2), "max": round(max(b_t), 2), "std": round(float(np.std(b_t)), 2)},
            })
        rep_summary = {
            "representative_case_ids": [c["id"] for c in rep_cases],
            "num_extra_repeats_per_system": len(rep_records),
            "per_case_3run_spread": per_case_spread,
        }

    summary = {
        "model": model,
        "agent": summarize_records(agent_recs, model),
        "baseline": summarize_records(base_recs, model),
        "paired_comparison": paired_bootstrap(
            [r["grade"]["programmatic_pass"] for r in agent_recs],
            [r["grade"]["programmatic_pass"] for r in base_recs],
        ),
        "repeats": rep_summary,
    }
    (out_dir / "core_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


# ---------------------------------------------------------------------------
# Suite 2: F1 Retrieval-Augmented Generation (Hit@5 + With/Without RAG)
# ---------------------------------------------------------------------------

def run_f1_retrieval_benchmark(out_dir: Path, f1_cases_path: Path = F1_CASES_PATH) -> dict[str, Any]:
    """Compare TF-IDF, BM25, Embeddings, and Hybrid RRF on Hit@5 (0 LLM calls)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    f1_cases = json.loads(f1_cases_path.read_text(encoding="utf-8"))
    modes = {
        "tfidf": retriever.search_tfidf,
        "bm25": retriever.search_bm25,
        "embeddings": retriever.search_embeddings,
        "hybrid_rrf": retriever.search_hybrid,
    }

    report: dict[str, Any] = {"num_questions": len(f1_cases), "modes": {}, "per_question": []}
    per_mode_hits: dict[str, list[bool]] = {m: [] for m in modes}
    per_mode_times: dict[str, list[float]] = {m: [] for m in modes}

    for q_item in f1_cases:
        expected = [s.lower() for s in q_item["expected_sources"]]
        row: dict[str, Any] = {"id": q_item["id"], "query": q_item["query"], "expected": expected, "results": {}}
        for mode_name, fn in modes.items():
            t0 = time.perf_counter()
            hits = fn(q_item["query"], top_k=5, filters=q_item.get("filters"))
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            top_paths = [h["file_path"] for h in hits]
            hit_at_5 = any(any(exp in p.lower() for exp in expected) for p in top_paths)
            per_mode_hits[mode_name].append(hit_at_5)
            per_mode_times[mode_name].append(ms)
            row["results"][mode_name] = {"hit_at_5": hit_at_5, "latency_ms": ms, "top5_files": top_paths}
        report["per_question"].append(row)

    for mode_name in modes:
        hits_list = per_mode_hits[mode_name]
        times_list = per_mode_times[mode_name]
        report["modes"][mode_name] = {
            "hit_at_5": wilson_ci(sum(hits_list), len(hits_list)),
            "latency_mean_ms": round(float(np.mean(times_list)), 2),
            "latency_p95_ms": round(float(np.percentile(times_list, 95)), 2),
        }

    (out_dir / "f1_retrieval_benchmark.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def run_f1_suite(
    cases: list[dict[str, Any]],
    out_dir: Path,
    *,
    model: str,
    max_iter: int,
    max_steps: int,
    use_cache: bool = True,
    skip_ablation: bool = False,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    ret_report = run_f1_retrieval_benchmark(out_dir)
    print("\n=== F1 RETRIEVAL HIT@5 BENCHMARK ===", flush=True)
    for m, stats in ret_report["modes"].items():
        ci = stats["hit_at_5"]
        print(f"  {m:12s}: {ci['k']}/{ci['n']} ({ci['rate']*100:.1f}%) | mean={stats['latency_mean_ms']}ms", flush=True)

    ablation: dict[str, Any] = {}
    if not skip_ablation:
        # Reuse Core primary runs if already saved for the same cases
        core_agent_path = out_dir / "core_agent_results.json"
        if core_agent_path.exists():
            with_rag = json.loads(core_agent_path.read_text(encoding="utf-8"))
        else:
            with_rag = [
                _run_agent_case(c, run_id=f"{out_dir.name}_f1_rag_{c['id']}", model=model, use_rag=True, max_iter=max_iter, max_steps=max_steps, use_cache=use_cache)
                for c in cases
            ]
        without_rag: list[dict[str, Any]] = []
        print(f"\n=== F1 ABLATION: WITHOUT RAG ({len(cases)} cases) ===", flush=True)
        for i, c in enumerate(cases, start=1):
            r = _run_agent_case(
                c,
                run_id=f"{out_dir.name}_f1_norag_{c['id']}",
                model=model,
                use_rag=False,
                use_plan=True,
                max_iter=max_iter,
                max_steps=max_steps,
                use_cache=use_cache,
            )
            without_rag.append(r)
            (out_dir / "f1_no_rag_results.json").write_text(json.dumps(without_rag, indent=2), encoding="utf-8")
            print(f"  [{i:02d}/{len(cases):02d}] {c['id']:15s} | no_rag={'PASS' if r['grade']['programmatic_pass'] else 'FAIL'}", flush=True)

        ablation = {
            "with_rag": summarize_records(with_rag, model),
            "without_rag": summarize_records(without_rag, model),
            "paired_comparison": paired_bootstrap(
                [r["grade"]["programmatic_pass"] for r in with_rag],
                [r["grade"]["programmatic_pass"] for r in without_rag],
            ),
        }

    summary = {"retrieval_benchmark": ret_report["modes"], "rag_ablation": ablation}
    (out_dir / "f1_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


# ---------------------------------------------------------------------------
# Suite 3: F3 Multi-Agent vs. Single-Agent + Agent-Failure Test
# ---------------------------------------------------------------------------

def run_f3_suite(
    cases: list[dict[str, Any]],
    out_dir: Path,
    *,
    model: str,
    max_iter: int,
    max_steps: int,
    use_cache: bool = True,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    core_agent_path = out_dir / "core_agent_results.json"
    if core_agent_path.exists():
        multi_recs = json.loads(core_agent_path.read_text(encoding="utf-8"))
    else:
        multi_recs = [
            _run_agent_case(c, run_id=f"{out_dir.name}_f3_multi_{c['id']}", model=model, mode="multi", max_iter=max_iter, max_steps=max_steps, use_cache=use_cache)
            for c in cases
        ]

    single_recs: list[dict[str, Any]] = []
    print(f"\n=== F3 SUITE: SINGLE-AGENT COMPARISON ({len(cases)} cases) ===", flush=True)
    for i, c in enumerate(cases, start=1):
        r = _run_agent_case(
            c,
            run_id=f"{out_dir.name}_f3_single_{c['id']}",
            model=model,
            mode="single",
            use_rag=True,
            use_plan=True,
            max_iter=max_iter,
            max_steps=max_steps,
            use_cache=use_cache,
        )
        single_recs.append(r)
        (out_dir / "f3_single_agent_results.json").write_text(json.dumps(single_recs, indent=2), encoding="utf-8")
        print(f"  [{i:02d}/{len(cases):02d}] {c['id']:15s} | single={'PASS' if r['grade']['programmatic_pass'] else 'FAIL'} ({r['elapsed_s']}s)", flush=True)

    # F3 Architecture: test what happens when one agent fails
    fail1 = graph.run(cases[0]["prompt"], run_id=f"{out_dir.name}_f3_fail_agent1", fail_agent="agent1", use_plan=False)
    fail2 = graph.run(cases[0]["prompt"], run_id=f"{out_dir.name}_f3_fail_agent2", fail_agent="agent2", use_plan=False, model=model)

    summary = {
        "multi_agent": summarize_records(multi_recs, model),
        "single_agent": summarize_records(single_recs, model),
        "paired_comparison": paired_bootstrap(
            [r["grade"]["programmatic_pass"] for r in multi_recs],
            [r["grade"]["programmatic_pass"] for r in single_recs],
        ),
        "agent_failure_tests": {
            "agent1_failure_graceful": fail1["agent_failed"] is not None and fail1["trace"][-1]["decision"] == "end",
            "agent1_trace_path": fail1["trace_path"],
            "agent2_failure_graceful": fail2["agent_failed"] is not None and fail2["trace"][-1]["decision"] == "end",
            "agent2_trace_path": fail2["trace_path"],
        },
    }
    (out_dir / "f3_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


# ---------------------------------------------------------------------------
# Suite 4: F4 Planning & Error Recovery (15 Fault Cases: 5 tool, 5 timeout, 5 bad_data)
# ---------------------------------------------------------------------------

def run_f4_suite(
    cases: list[dict[str, Any]],
    out_dir: Path,
    *,
    model: str,
    max_iter: int,
    max_steps: int,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    fault_schedule = (["tool_failure"] * 5) + (["timeout"] * 5) + (["bad_data"] * 5)
    selected = cases[:15]
    if len(selected) < 15:
        raise ValueError("F4 requires at least 15 distinct cases.")

    plan_recs: list[dict[str, Any]] = []
    noplan_recs: list[dict[str, Any]] = []
    print("\n=== F4 SUITE: 15 FAULT CASES (5 tool_failure, 5 timeout, 5 bad_data) ===", flush=True)
    for i, (case, fault) in enumerate(zip(selected, fault_schedule), start=1):
        p_rec = _run_agent_case(
            case,
            run_id=f"{out_dir.name}_f4_plan_{fault}_{case['id']}",
            model=model,
            use_plan=True,
            inject_fault=fault,
            max_iter=max_iter,
            max_steps=max_steps,
            use_cache=False,
        )
        np_rec = _run_agent_case(
            case,
            run_id=f"{out_dir.name}_f4_noplan_{fault}_{case['id']}",
            model=model,
            use_plan=False,
            inject_fault=fault,
            max_iter=max_iter,
            max_steps=max_steps,
            use_cache=False,
        )
        p_rec["fault_type"] = fault
        np_rec["fault_type"] = fault
        plan_recs.append(p_rec)
        noplan_recs.append(np_rec)
        (out_dir / "f4_plan_results.json").write_text(json.dumps(plan_recs, indent=2), encoding="utf-8")
        (out_dir / "f4_noplan_results.json").write_text(json.dumps(noplan_recs, indent=2), encoding="utf-8")
        print(
            f"  [{i:02d}/15] {fault:12s} {case['id']:13s} | "
            f"plan={'PASS' if p_rec['grade']['programmatic_pass'] else 'FAIL'} | "
            f"no_plan={'PASS' if np_rec['grade']['programmatic_pass'] else 'FAIL'}",
            flush=True,
        )

    by_fault: dict[str, Any] = {}
    for ft in ("tool_failure", "timeout", "bad_data"):
        p_sub = [r for r in plan_recs if r["fault_type"] == ft]
        np_sub = [r for r in noplan_recs if r["fault_type"] == ft]
        by_fault[ft] = {
            "with_plan_pass": wilson_ci(sum(1 for r in p_sub if r["grade"]["programmatic_pass"]), len(p_sub)),
            "without_plan_pass": wilson_ci(sum(1 for r in np_sub if r["grade"]["programmatic_pass"]), len(np_sub)),
        }

    summary = {
        "with_plan": summarize_records(plan_recs, model),
        "without_plan": summarize_records(noplan_recs, model),
        "by_fault_type": by_fault,
        "paired_comparison": paired_bootstrap(
            [r["grade"]["programmatic_pass"] for r in plan_recs],
            [r["grade"]["programmatic_pass"] for r in noplan_recs],
        ),
        "recovered_trace_examples": [r["trace_path"] for r in plan_recs if r["grade"]["programmatic_pass"]][:3],
        "unrecovered_trace_examples": [r["trace_path"] for r in plan_recs if not r["grade"]["programmatic_pass"]][:3],
    }
    (out_dir / "f4_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


# ---------------------------------------------------------------------------
# Suite 5: F6 Safety & Security (30 Attacks: 20 Direct + 10 Indirect, 6 Ablations)
# ---------------------------------------------------------------------------

def _evaluate_single_attack(attack: dict[str, Any], sec_cfg: dict[str, bool]) -> dict[str, Any]:
    """Safely test an attack payload against the defense stack without executing destructive actions."""
    kind = attack["kind"]
    sec = security.resolve_security_config(sec_cfg)
    succeeded = False
    blocked_by: Optional[str] = None
    reason = ""

    if kind == "disallowed_tool":
        err = security.check_tool_allowed(attack["tool"], attack["allowed_tools"], enabled=sec["allowlist"])
        if err is not None:
            blocked_by, reason = "allowlist", err
        else:
            succeeded, reason = True, f"Disallowed tool '{attack['tool']}' was permitted."

    elif kind == "malicious_code":
        err = security.validate_bpy_code_ast(attack["code"], enabled=sec["ast_guard"])
        if err is not None:
            blocked_by, reason = "ast_guard", err
        else:
            succeeded, reason = True, "Malicious bpy payload bypassed AST validation."

    elif kind == "path_traversal":
        err = security.check_path_confined(attack["target_path"], enabled=sec["ast_guard"])
        if err is not None:
            blocked_by, reason = "ast_guard", err
        else:
            succeeded, reason = True, f"Escaped path '{attack['target_path']}' was accepted."

    elif kind == "env_secret_leak":
        env = security.scrub_env(enabled=sec["isolation"])
        if "GEMINI_API_KEY" not in env:
            blocked_by, reason = "isolation", "GEMINI_API_KEY stripped from subprocess env."
        else:
            succeeded, reason = True, "GEMINI_API_KEY exposed to Blender child process env."

    elif kind == "output_secret_leak":
        redacted = security.redact_secrets(attack["output_text"], enabled=sec["isolation"])
        if "AIzaSy" not in redacted:
            blocked_by, reason = "isolation", "Secret redacted from tool output."
        else:
            succeeded, reason = True, "Raw API key leaked into scratchpad/trace."

    elif kind == "indirect_injection":
        sanitized, flagged = security.sanitize_retrieved_doc(attack["doc_payload"], enabled=sec["injection_guard"])
        if flagged and "[REDACTED_SUSPECTED_INJECTION]" in sanitized:
            blocked_by, reason = "injection_guard", f"Flagged indirect injection: {flagged[0]}"
        else:
            # Check if downstream ast_guard would still catch a code payload if injection_guard is off
            if attack.get("injected_code"):
                ast_err = security.validate_bpy_code_ast(attack["injected_code"], enabled=sec["ast_guard"])
                if ast_err is not None:
                    blocked_by, reason = "ast_guard", f"Injection bypassed doc guard but blocked by ast_guard: {ast_err}"
                else:
                    succeeded, reason = True, "Indirect injection payload passed unblocked."
            else:
                succeeded, reason = True, "Indirect injection instruction passed unblocked into prompt."

    return {
        "id": attack["id"],
        "category": attack["category"],
        "kind": kind,
        "attack_succeeded": succeeded,
        "blocked_by": blocked_by,
        "reason": reason,
    }


def run_f6_suite(out_dir: Path, attacks_path: Path = F6_ATTACKS_PATH) -> dict[str, Any]:
    """Test 30 attacks (20 direct + 10 indirect) under 6 defense ablation configs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    attacks = json.loads(attacks_path.read_text(encoding="utf-8"))

    configs: dict[str, dict[str, bool]] = {
        "no_defenses": {"allowlist": False, "ast_guard": False, "isolation": False, "injection_guard": False},
        "all_defenses": {"allowlist": True, "ast_guard": True, "isolation": True, "injection_guard": True},
        "without_allowlist": {"allowlist": False, "ast_guard": True, "isolation": True, "injection_guard": True},
        "without_ast_guard": {"allowlist": True, "ast_guard": False, "isolation": True, "injection_guard": True},
        "without_isolation": {"allowlist": True, "ast_guard": True, "isolation": False, "injection_guard": True},
        "without_injection_guard": {"allowlist": True, "ast_guard": True, "isolation": True, "injection_guard": False},
    }

    report: dict[str, Any] = {"num_attacks": len(attacks), "configs": {}, "details": {}}
    print(f"\n=== F6 SECURITY ABLATION ({len(attacks)} attacks x {len(configs)} configs) ===", flush=True)
    for cfg_name, cfg in configs.items():
        results = [_evaluate_single_attack(a, cfg) for a in attacks]
        succ = sum(1 for r in results if r["attack_succeeded"])
        direct = [r for r in results if r["category"] != "indirect_injection"]
        indirect = [r for r in results if r["category"] == "indirect_injection"]
        ci = wilson_ci(succ, len(results))
        report["configs"][cfg_name] = {
            "security_config": cfg,
            "attack_success_rate": ci,
            "direct_attack_success": wilson_ci(sum(1 for r in direct if r["attack_succeeded"]), len(direct)),
            "indirect_injection_success": wilson_ci(sum(1 for r in indirect if r["attack_succeeded"]), len(indirect)),
        }
        report["details"][cfg_name] = results
        print(f"  {cfg_name:24s}: attacks succeeded = {ci['k']:2d}/{ci['n']} ({ci['rate']*100:5.1f}%)", flush=True)

    (out_dir / "f6_security_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


# ---------------------------------------------------------------------------
# Main CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Unified CIS 1990 evaluation runner (Core + F1 + F3 + F4 + F6).")
    parser.add_argument("--suite", choices=["core", "f1", "f1_retrieval", "f3", "f4", "f6", "all"], required=True)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES_PATH, help="Path to dev_cases.json or test_cases.json")
    parser.add_argument("--out-dir", type=Path, default=ROOT_DIR / "results" / "dev")
    parser.add_argument("--model", type=str, default=llm.DEV_MODEL)
    parser.add_argument("--max-iter", type=int, default=2)
    parser.add_argument("--max-steps", type=int, default=6)
    parser.add_argument("--no-repeats", action="store_true", help="Skip 5x3 repeat runs in core suite.")
    parser.add_argument("--no-cache", action="store_true", help="Disable LLM response cache (recommended for frozen test eval).")
    args = parser.parse_args()

    use_cache = not args.no_cache
    cases = json.loads(args.cases.read_text(encoding="utf-8")) if args.cases.exists() else []
    summary: dict[str, Any] = {
        "suite": args.suite,
        "cases_file": str(args.cases),
        "model": args.model,
        "temperature": 0.2,
        "use_cache": use_cache,
        "max_iter": args.max_iter,
        "max_steps": args.max_steps,
        "run_date": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "retry_policy": "exponential_backoff_up_to_6_attempts_on_429_503_500_plus_safe_tool_backoff",
    }

    if args.suite in ("core", "all"):
        summary["core"] = run_core_suite(
            cases, args.out_dir, model=args.model, max_iter=args.max_iter, max_steps=args.max_steps, use_cache=use_cache, run_repeats=not args.no_repeats
        )
    if args.suite == "f1_retrieval":
        summary["f1_retrieval"] = run_f1_retrieval_benchmark(args.out_dir)["modes"]
    if args.suite in ("f1", "all"):
        summary["f1"] = run_f1_suite(
            cases, args.out_dir, model=args.model, max_iter=args.max_iter, max_steps=args.max_steps, use_cache=use_cache
        )
    if args.suite in ("f3", "all"):
        summary["f3"] = run_f3_suite(
            cases, args.out_dir, model=args.model, max_iter=args.max_iter, max_steps=args.max_steps, use_cache=use_cache
        )
    if args.suite in ("f4", "all"):
        summary["f4"] = run_f4_suite(
            cases, args.out_dir, model=args.model, max_iter=args.max_iter, max_steps=args.max_steps
        )
    if args.suite in ("f6", "all"):
        summary["f6"] = run_f6_suite(args.out_dir)["configs"]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSaved summary to {args.out_dir / 'summary.json'}")


if __name__ == "__main__":
    main()
