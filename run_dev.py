"""
run_dev.py - Run the 15 dev cases (5 easy, 5 medium, 5 hard) and grade programmatically.
"""
from __future__ import annotations

import argparse
import json
import struct
import time
import zlib
from pathlib import Path
from typing import Any

import numpy as np

import graph
from llm import DEV_MODEL

ROOT_DIR = Path(__file__).parent
DEV_CASES_PATH = ROOT_DIR / "data" / "dev_cases.json"
RESULTS_PATH = ROOT_DIR / "renders" / "dev_results.json"


def check_png_non_blank(png_path: str | Path) -> tuple[bool, dict[str, Any]]:
    """Decode an RGBA/RGB 8-bit PNG in pure Python and verify it has visible non-uniform pixels."""
    p = Path(png_path)
    if not p.exists() or p.stat().st_size == 0:
        return False, {"reason": "missing_or_empty_file"}

    data = p.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return False, {"reason": "invalid_png_header"}

    pos = 8
    width = height = bit_depth = color_type = 0
    idat = bytearray()
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type = struct.unpack(">IIBB", chunk[:10])
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break

    if width == 0 or height == 0 or bit_depth != 8:
        return False, {"reason": f"unsupported_png_{width}x{height}_bd{bit_depth}"}

    channels = {2: 3, 6: 4, 0: 1, 4: 2}.get(color_type, 4)
    raw = zlib.decompress(bytes(idat))
    stride = width * channels
    # Reconstruct scanlines (handle PNG filter types 0..4)
    out = np.zeros((height, stride), dtype=np.uint8)
    for y in range(height):
        filt = raw[y * (stride + 1)]
        row = np.frombuffer(raw[y * (stride + 1) + 1 : (y + 1) * (stride + 1)], dtype=np.uint8).astype(np.int32)
        if filt == 0:
            recon = row
        elif filt == 1:
            recon = row.copy()
            for x in range(channels, stride):
                recon[x] = (recon[x] + recon[x - channels]) & 0xFF
        elif filt == 2:
            prev = out[y - 1].astype(np.int32) if y > 0 else np.zeros(stride, dtype=np.int32)
            recon = (row + prev) & 0xFF
        elif filt == 3:
            prev = out[y - 1].astype(np.int32) if y > 0 else np.zeros(stride, dtype=np.int32)
            recon = row.copy()
            for x in range(stride):
                left = recon[x - channels] if x >= channels else 0
                recon[x] = (recon[x] + ((left + prev[x]) >> 1)) & 0xFF
        elif filt == 4:
            prev = out[y - 1].astype(np.int32) if y > 0 else np.zeros(stride, dtype=np.int32)
            recon = row.copy()
            for x in range(stride):
                a = recon[x - channels] if x >= channels else 0
                b = prev[x]
                c = prev[x - channels] if (y > 0 and x >= channels) else 0
                p_val = a + b - c
                pa, pb, pc = abs(p_val - a), abs(p_val - b), abs(p_val - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                recon[x] = (recon[x] + pr) & 0xFF
        else:
            recon = row
        out[y] = recon.astype(np.uint8)

    img = out.reshape((height, width, channels))
    if channels == 4:
        mask = img[:, :, 3] > 10
        visible = img[mask][:, :3]
    else:
        visible = img.reshape(-1, channels)

    if len(visible) < 100:
        return False, {"reason": "nearly_fully_transparent", "visible_pixels": int(len(visible))}

    std_rgb = float(np.std(visible.astype(np.float32)))
    mean_rgb = float(np.mean(visible.astype(np.float32)))
    non_blank = std_rgb > 2.0 and mean_rgb > 2.0
    return non_blank, {
        "visible_pixels": int(len(visible)),
        "mean_rgb": round(mean_rgb, 2),
        "std_rgb": round(std_rgb, 2),
    }


def grade_case(case: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Programmatic grading: render succeeded, non-blank PNG, ShaderBall assigned, required nodes present."""
    render_paths = result.get("render_paths", [])
    render_ok = len(render_paths) > 0 and result.get("last_error") is None
    png_ok, png_stats = check_png_non_blank(render_paths[-1]) if render_paths else (False, {"reason": "no_render"})

    shader_path = Path(result.get("shader_path", ""))
    code = shader_path.read_text(encoding="utf-8", errors="ignore") if shader_path.exists() else ""
    assigned_ok = "ShaderBall" in code and "materials" in code

    req_all = case.get("required_nodes", [])
    missing_all = [n for n in req_all if n not in code]

    req_any = case.get("required_nodes_any", [])
    any_ok = (not req_any) or any(n in code for n in req_any)

    nodes_ok = (len(missing_all) == 0) and any_ok
    passed_prog = render_ok and png_ok and assigned_ok and nodes_ok

    return {
        "programmatic_pass": passed_prog,
        "agent2_passed": bool(result.get("passed")),
        "render_ok": render_ok,
        "png_ok": png_ok,
        "png_stats": png_stats,
        "assigned_ok": assigned_ok,
        "nodes_ok": nodes_ok,
        "missing_nodes": missing_all,
        "required_any_ok": any_ok,
    }


def main():
    parser = argparse.ArgumentParser(description="Run dev cases through multi-agent graph.")
    parser.add_argument("--model", type=str, default=DEV_MODEL)
    parser.add_argument("--max-iter", type=int, default=3)
    parser.add_argument("--max-steps", type=int, default=12)
    parser.add_argument("--mode", choices=["multi", "single"], default="multi")
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    cases = json.loads(DEV_CASES_PATH.read_text(encoding="utf-8"))
    if args.limit:
        cases = cases[: args.limit]

    all_records: list[dict[str, Any]] = []
    for i, case in enumerate(cases, start=1):
        t0 = time.perf_counter()
        res = graph.run(
            case["prompt"],
            run_id=case["id"],
            mode=args.mode,
            max_iter=args.max_iter,
            max_steps=args.max_steps,
            model=args.model,
            use_cache=not args.no_cache,
        )
        elapsed = round(time.perf_counter() - t0, 2)
        grade = grade_case(case, res)

        rec = {
            "id": case["id"],
            "difficulty": case["difficulty"],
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
            "trace_path": res.get("trace_path"),
            "grade": grade,
        }
        all_records.append(rec)
        status = "PASS" if grade["programmatic_pass"] else "FAIL"
        print(
            f"[{i:02d}/{len(cases):02d}] {case['id']} ({case['difficulty']:6s}) -> {status} "
            f"| agent2={grade['agent2_passed']} | iters={res['iterations']} steps={res['steps']} "
            f"| {elapsed}s | tok={res['input_tokens']}+{res['output_tokens']}",
            flush=True,
        )
        RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        RESULTS_PATH.write_text(json.dumps(all_records, indent=2), encoding="utf-8")

    # Summary
    n = len(all_records)
    prog_pass = sum(1 for r in all_records if r["grade"]["programmatic_pass"])
    a2_pass = sum(1 for r in all_records if r["grade"]["agent2_passed"])
    times = [r["elapsed_s"] for r in all_records]
    mean_t = round(float(np.mean(times)), 2) if times else 0.0
    p95_t = round(float(np.percentile(times, 95)), 2) if times else 0.0
    tot_in = sum(r["input_tokens"] for r in all_records)
    tot_out = sum(r["output_tokens"] for r in all_records)
    print("\n=== DEV SUMMARY ===")
    print(f"Programmatic pass: {prog_pass}/{n} | Agent2 visual pass: {a2_pass}/{n}")
    for diff in ("easy", "medium", "hard"):
        sub = [r for r in all_records if r["difficulty"] == diff]
        if sub:
            sp = sum(1 for r in sub if r["grade"]["programmatic_pass"])
            sa = sum(1 for r in sub if r["grade"]["agent2_passed"])
            print(f"  {diff:6s}: prog={sp}/{len(sub)} | agent2={sa}/{len(sub)}")
    print(f"Latency: mean={mean_t}s, p95={p95_t}s | Total tokens: in={tot_in}, out={tot_out}")


if __name__ == "__main__":
    main()
