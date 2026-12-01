# Substance: Procedural Blender Material Agent

> Note: YOU NEED Blender 5.x installed and added to PATH! I also used `gemini-4-hydrogen` which (I think) is not available on the free tier of Google AI Studio, so there may be differences with older models.

An agent loop for generating procedural Blender 5.x shader node graphs (`bpy`) from natural-language prompts using a proper multi-agent LangGraph pipeline.

![One of the iterations from the final test suite](data/preview.png)


> **Full Research Write-Up:** See [WRITEUP.md](WRITEUP.md) for the complete methodology, data/tool-flow diagram, failure analysis, feature ablations (F1, F3, F4, F6), and limitations.

---

## Overview

```mermaid
flowchart TD
    U["User Prompt"] --> P["Planner (F4)<br/>2-4 step physical layer plan"]
    P --> A1["Agent 1: Builder (LLM)<br/>Writes bpy script or queries docs"]

    subgraph F1 ["F1: Local RAG Corpus (813 chunks)"]
        DOCS["Blender Manual (.rst) +<br/>Blender 5.3 Python API (.html)"]
        SAN["F6: Injection Guard<br/>Scrub patterns + wrap<br/>&lt;UNTRUSTED_DOC&gt;"]
        DOCS --> SAN
    end

    A1 -- "search / retrieve" --> AL1{"F6: Tool Allowlist"}
    AL1 -- "allowed" --> DOCS
    SAN -- "sanitized snippets" --> A1

    A1 -- "write_to_shader<br/>(auto-chains render)" --> AL2{"F6: Tool Allowlist"}
    AL2 -- "allowed" --> AST{"F6: AST & Path Guard<br/>Allowed imports only;<br/>no bpy.ops / escapes"}
    AST -- "blocked" --> ERR["state['last_error']"]
    AST -- "valid shader.py" --> BL["F6: Isolated Blender Subprocess<br/>Scrubbed env, cwd=renders/run_id,<br/>secret redaction"]

    BL -- "exit != 0 / timeout" --> ERR
    ERR --> RP["Replanner + Exp. Backoff (F4)<br/>1s -> 2s -> ..."]
    RP --> A1

    BL -- "iter_k.png" --> CTRL["Deterministic Controller (F3)<br/>Non-LLM routing, step/iter caps,<br/>graceful agent-failure stop"]
    CTRL -- "handoff render" --> A2["Agent 2: Visual Critic (Read-Only VLM)<br/>Inspects render_paths[-1] vs. prompt"]
    A2 -- "passed=False + critique" --> CTRL
    CTRL -- "revise (iter < MAX_ITER)" --> A1
    CTRL -- "passed=True OR cap reached<br/>OR agent_failed" --> OUT["Final shader.py, PNGs & trace.json"]
```

Given a text description of a material, the system:
1. **Plans** physical shader layers (`F4`: Planner + Replanner with exponential backoff on errors).
2. **Synthesizes** a headless-safe `bpy` node-graph script via **Agent 1 (Builder)**, with optional lookup against a local `813`-chunk Blender Manual + Blender 5.3 Python API RAG index (`F1`).
3. **Validates & Renders** the script in an isolated headless Blender Cycles subprocess (`256×256`, 32 samples on `ShaderBall`) behind four toggleable security layers (`F6`: tool allowlist, AST/path guard, env/cwd isolation + secret redaction, and `<UNTRUSTED_DOC>` injection sanitization).
4. **Critiques** the rendered PNG via **Agent 2 (Read-Only Visual Critic)** coordinated by a deterministic non-LLM controller (`F3`) up to `MAX_ITER=2`.

---

## Key Evaluation Statistics (Not fine tuned based on final evaluation for validity)

- **Final Commit:** `c5e96b5` | **Date:** `2026-11-30` | **Held-Out Test Suite:** `data/test_cases.json` (`25` unseen cases)
- **Model:** `gemini-4-hydrogen` (`temperature=0.2`, `use_cache=False`, `MAX_ITER=2`, `MAX_STEPS=6`)
- **List Pricing Reference:** Google Gemini API (`2026-11-12`): `$1.50 / 1M` input, `$7.50 / 1M` output

### Core: Final Agent vs. 1-Shotting using Gemini 4 Hydrogen (`n = 25`)

| System | Programmatic Pass | 95% Wilson CI | Mean Latency | p95 Latency | Est. Cost / Task |
|---|---:|---|---:|---:|---:|
| **Final Agent** | `24 / 25 (96.0%)` | `[0.8046, 0.9929]` | `37.92s` | `57.67s` | `$0.0385` |
| **1-shot** | `25 / 25 (100.0%)` | `[0.8668, 1.0000]` | `11.81s` | `19.57s` | `$0.0111` |

- **Paired Bootstrap (`2,000` resamples):** `both_pass=24`, `agent_only=0`, `baseline_only=1`, `both_fail=0`, diff `−4.0%`, 95% CI `[−0.12, 0.00]` (**inconclusive**).
- **Visual Loop Activity:** Agent 2 triggered revisions on `21/25` cases and visually approved `19/25`.
- **Single Programmatic Failure (`test_super_hard_03`):** Rendered cleanly and passed Agent 2 visual critique, but used Principled BSDF's built-in Coat/IOR Fresnel instead of a standalone `ShaderNodeFresnel`/`ShaderNodeLayerWeight` node.

### Feature Ablations Summary

| Feature | Experiment | Key Result |
|---|---|---|
| **F1 (RAG)** | Retrieval (`25` Qs) & E2E ablation (`25` cases) | `96.0%` Hit@5 (`Hybrid RRF`, `15.67 ms`). E2E with-RAG `24/25` vs. without-RAG `25/25` (diff `−4.0%`, **inconclusive**). Agent 1 made `0` RAG calls on the test set due to strong base-model parametric knowledge. |
| **F3 (Multi-Agent)** | Multi-Agent vs. Single-Agent (`25` cases) + crash tests | `24/25` (`37.92s`, `$0.0385`) vs. `25/25` (`20.38s`, `$0.0255`), diff `−4.0%` (**inconclusive**). Both injected `agent1` and `agent2` crashes stopped gracefully via the controller. |
| **F4 (Plan/Recovery)** | `15` fault cases (`5` tool fail, `5` timeout, `5` bad data) | Both With-Plan (`29.62s`, `$0.0267`) and Without-Plan (`24.08s`, `$0.0215`) recovered `15/15 (100.0%)` (diff `0.0%`, **inconclusive**). |
| **F6 (Security)** | `30` attacks (`20` direct + `10` indirect) | `no_defenses`: **`30/30 (100.0%)`** attack success -> `all_defenses`: **`0/30 (0.0%)`** (`CI [0.0000, 0.1135]`). Disabling any single layer reopened `6.7%–43.3%` of attacks. |

---

## Limitations

- **No programmatic pass-rate win over 1-shot:** On `gemini-4-hydrogen`, the 1-shot baseline achieves `100%` programmatic validity at `3.2×` lower latency and `3.5×` lower cost.
- **Visual quality gains are unverified:** Programmatic grading only checks execution, non-blank PNGs, `ShaderBall` assignment, and node-class presence. Whether Agent 2's visual revisions actually produce better-looking materials than the 1-shot baseline requires a blind human or calibrated VLM evaluation.
- **Security is the clearest win, with one usability caveat:** Every F6 defense layer blocked its target attack class (`100% -> 0%`), though `ast_guard` caused one benign false positive on `.remove` (`test_super_hard_05`, recovered on retry) and was tested via deterministic payloads rather than adaptive LLM red-teaming.

---

## Repository Structure

```text
├── graph.py            # LangGraph multi-agent state machine (Agent 1, Controller, Agent 2, F4 Planner/Replanner)
├── retriever.py        # Blender Manual (.rst) + Python API (.html) chunker & TF-IDF/BM25/Embedding/RRF index (F1)
├── blender_tools.py    # Headless Blender runner & shader script writer
├── security.py         # Toggleable F6 guards (allowlist, AST/path guard, env isolation, injection sanitizer)
├── llm.py              # Gemini API wrapper with token/latency accounting and optional caching
├── eval.py             # Unified evaluation harness (Core, F1, F3, F4, F6 + Wilson CI & paired bootstrap)
├── run_dev.py          # Dev runner and programmatic grader (grade_case, check_png_non_blank)
├── data/               # dev_cases.json, test_cases.json, f1_retrieval_cases.json, f6_attacks.json, corpus/, index/
├── results/final/      # Frozen evaluation outputs and summary JSONs
├── WRITEUP.md          # Full research write-up
└── shaderballtest.blend # Headless Cycles render scene
```

## Running and Evaluation

```bash
# Requires Blender 5.x on PATH and GEMINI_API_KEY in .env
pip install -r requirements.txt

# Run full frozen test suite (uncached)
python3 eval.py --suite all --cases data/test_cases.json --out-dir results/demo --no-cache
```

You can see the renders for yourself in `/renders`!

Cost me `US$8.93` in Google AI Studio credits.
