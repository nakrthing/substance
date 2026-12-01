# Substance: Procedural Blender Material Synthesis via a Multi-Agent Loop

- **Final Commit:** `c5e96b5` | **Date:** `2026-11-30`
- **Model:** `gemini-4-hydrogen` (`temperature=0.2`, `use_cache=False`)
- **Renderer:** Blender `5.0.0`, Cycles (`32` samples, `256×256`, `shaderballtest.blend`)
- **Claimed Features:** F1 (RAG), F3 (Multi-Agent Coordination), F4 (Planning & Error Recovery), F6 (Safety & Security)

---

## 1. Task and Success Criteria

The task is to synthesize a material in Blender 5.x: given a natural-language description of a substance (e.g., *oxidized brass ship porthole with turquoise salt-crust spots* or *snow-dusted frozen cobblestone*), the system must generate a standalone Python (`bpy`) script that constructs a procedural shader node graph, connects it to a `Material Output` node, assigns it to the `ShaderBall` object in `shaderballtest.blend`, and renders a preview image in headless Cycles. (Cycles is one of Blender’s render engines.) This runs Blender 5.x on **your device**, so you need that installed to run the test suite! See `requirements.txt`.

### Programmatic Success Criteria

I wanted to keep this deterministic but also didn’t want a LLM judge so I started with `grade_case()` in `run_dev.py` which defines a simple **programmatic pass** requiring all four conditions to hold simultaneously:

1. **Clean Execution (`render_ok`):** Headless Blender exits with code `0` (`--python-exit-code 1`) and produces at least one render path with `last_error is None`.
2. **Non-Blank Output (`png_ok`):** The final rendered PNG decodes cleanly, contains at least `100` visible pixels (alpha `> 10`), and exhibits non-uniform color (`std_rgb > 2.0` and `mean_rgb > 2.0`).
3. **Target Assignment (`assigned_ok`):** The generated `shader.py` assigns the created material to `ShaderBall` (`"ShaderBall" in code` and `"materials" in code`).
4. **Structural Node Coverage (`nodes_ok`):** The script instantiates all required Blender shader node classes specified for that prompt (`required_nodes`, plus at least one node from `required_nodes_any` when defined).

**Note:** These criteria imply proper execution and a valid node-graph structure, not faithfulness to the prompt. Whether the rendered material truly looks like the prompt is critiqued during generation by Agent 2 (a vision model). So it might pass this test while still looking like trash

---

## 2. Design and Data/Tool-Flow

The system is implemented as a LangGraph state machine (`graph.py`) with two LLM roles separated by a deterministic Python controller, backed by a local hybrid documentation retriever (`retriever.py`), a headless Blender execution harness (`blender_tools.py`), and four independently toggleable security guards (`security.py`).

### Data and Tool-Flow Diagram

I got Gemini to generate me a Mermaid flowchart based on the codebase to clear things up from my original LangGraph. I’ve also attached the rough LangGraph I drew in Excalidraw.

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

Excalidraw Graph (my plan):

![Original Graph](data/lang_graph.png)

### Shared State and Architectural Choices

- **Shared `AgentState` (`TypedDict` in `graph.py`):** Agent 1 reads/writes `question`, `tool_call`, `scratchpad`, `steps`, `render_paths`, `last_error`, `plan`, and `plan_history`. Agent 2 has read-only access to `question` and `render_paths[-1]` and writes only `passed` and `critique`.
- **Deterministic Non-LLM Controller (F3):** Routing, error short-circuiting (`last_error` returns directly to Agent 1/Replanner without spending a vision call on Agent 2), termination (`passed == True`, `iteration >= MAX_ITER`, `steps >= MAX_STEPS`), and instant graceful shutdown on agent exceptions are handled in plain Python rather than an LLM supervisor.
- **Auto-Chained Write + Render:** Agent 1 is allowed to output a pure Python code block (was json + python, but came with many problems!!), to which then `write_to_shader` validates and writes `shader.py` and immediately invokes `render_command`, saving one full LLM turn per render iteration.
- **Headless-Safe `bpy` Subset:** Prompts and AST validation enforce `bpy.data` / `material.node_tree` manipulation and ban `bpy.ops.*`, which frequently fails or mutates scene state in headless background mode.
- **Toggleable Security Layers (F6):** All four defenses (`allowlist`, `ast_guard`, `isolation`, `injection_guard`) can be toggled independently via `security_config` for ablation testing.

---

## 3. Evaluation Protocol and Evidence (Section 4.2)

### Protocol

- **Data Split:** Tuning and bug fixes were performed exclusively on `data/dev_cases.json` (`25` cases: `8` easy, `9` medium, `8` hard). All reported results come from a single evaluation **that was not tuned or debugged based on.** (`eval.py --suite all`) on `data/test_cases.json` (`25` unseen held-out cases: `6` easy, `7` medium, `7` hard, `5` super_hard).
- **Substance’s Final Configuration:** Commit `c5e96b5`, model `gemini-4-hydrogen`, `temperature=0.2`, `use_cache=False` (100% uncached API calls), `MAX_ITER=2`, `MAX_STEPS=6`, Cycles `32` samples at `256×256`.
- **Baseline:** The "strongest simple alternative” you called for, in multi-agent evaluating, (`run_simple_baseline` in `eval.py`) is a single-shot LLM call with the same model, temperature, and Blender 5.x constraints, followed by one headless Blender render (no RAG, no planner, no visual critic loop).
- **Statistics:** Pass rates use 95% Wilson score intervals. Paired system comparisons use `2,000` paired-bootstrap resamples over matched case pairs; a difference is reported as **inconclusive** whenever `0` lies inside the 95% CI. Latency reports mean and sample p95. Costs use Google Gemini API list pricing as of `2026-11-12` (`$1.50 / 1M` input tokens, `$7.50 / 1M` output tokens).

### Core Results (25 Held-Out Cases)

Evidence: `results/final/core_summary.json`, `results/final/core_agent_results.json`, `results/final/core_baseline_results.json`.

| System | Programmatic Pass | 95% Wilson CI | Mean Latency | p95 Latency *(sample est.)* | Tokens (In + Out) | Est. Cost / Task | Total Est. Cost |
|---|---:|---|---:|---:|---:|---:|---:|
| **Final Agent** | **24 / 25 (96.0%)** | `[0.8046, 0.9929]` | `37.92s` | `57.67s` | `148,734 + 98,521` | `$0.0385` | `$0.962` |
| **Simple Baseline (1-shot)** | **25 / 25 (100.0%)** | `[0.8668, 1.0000]` | `11.81s` | `19.57s` | `3,934 + 36,186` | `$0.0111` | `$0.277` |

- **Paired Comparison (`2,000` bootstrap resamples):** `both_pass=24`, `agent_only=0`, `baseline_only=1`, `both_fail=0` -> observed diff `−4.0%`, 95% CI `[−0.12, 0.00]` -> **inconclusive** (`0` is inside the interval).
- **Visual Refinement Activity:** Agent 2 rejected the first render and triggered a revision on **21 / 25** cases, ultimately visually approving **19 / 25** cases within `MAX_ITER=2`.
- **Repeatability (`5` representative cases × `3` uncached runs, `results/final/core_repeats.json`):** Both systems passed `15 / 15` (`3/3` on every case). Baseline latency remained tight (`std` `0.31s–2.14s`), whereas Agent latency varied substantially (`std` `1.55s–11.68s`) depending on whether Agent 2 approved on iteration 1 or requested a second render. (Full table in Appendix A.)

**Note:** Yeah, the agent does not outperform a well-prompted 1-shot baseline on `gemini-4-hydrogen`; it is literally `3.2×` slower and `3.5×` more expensive. Agent 2 also wants revisions on 84% of cases. 😬✌️

---

## 4. Failure Analysis, Cost, and Latency

### Failure Analysis

Across the final test suite, ablations, and pre-final dev test suites, there was a few peculiar failure modes

1. **Total programmatic failure because it didn’t listen (`test_super_hard_03`):** A programmatic failure of the Final Agent (`renders/final_agent_test_super_hard_03/trace.json`). The prompt asked for an alien obsidian geode with *"Fresnel rim sheen."* Agent 1 implemented the sheen via Principled BSDF's built-in `IOR` and `Coat` parameters rather than instantiating a standalone `ShaderNodeFresnel` or `ShaderNodeLayerWeight` node. The render succeeded (`render_ok=True`, `png_ok=True`) and passed Agent 2's visual critique, yet failed `required_nodes_any`. Unfair! I think we won that
2. **False positive!! (`test_super_hard_05`):** During the core run, Agent 1 generated a script containing `.remove(...)` (standard in Blender for `nodes.remove` or `color_ramp.elements.remove`). The F6 `ast_guard` rejected it (`"Disallowed attribute access '.remove' in shader script."`) because `FORBIDDEN_ATTRS` blocks `.remove` to prevent `os.remove`. Agent 1 recovered on the next turn and passed, but that was a close call
3. **Ran out of step budget before critiques were fixed since `MAX_ITER=2` (happened on 6 / 25 core cases):** Six technically passing cases were still rejected by Agent 2 after 2 iterations: `test_easy_02` (chrome appeared too dark/black), `test_easy_03` (amber resin too murky), `test_easy_05` (magenta emission washed out to pastel pink), `test_med_07` (concentric brushed rings not visible), `test_hard_02` (glacier ice too dark/opaque), and `test_super_hard_04` (walnut wood grain showed white marble-like streaks). To be honest `shaderballtest.blend` was too dark of a scene. Also its 32 samples only :(
4. **Extremely concerning RAG failure when I implemented planning and switched from `gemini-3-flash-preview` to `gemini-4-hydrogen` (All `25 / 25` cases!!!):**  all 25 traces shows Agent 1 invoked `search`/`retrieve` **ZERO TIMES!!!**. Because `PLANNER_SYSTEM_PROMPT` instructed the planner to skip lookup when confident in Blender 5.x node names (to save calls), `gemini-4-hydrogen` relied entirely on parametric memory. `gemini-3-flash-preview` did not. So, F1 *was* implemented, but was not used **at all**
5. **Early Development bugs (fixed before commit `c5e96b5`):** Earlier dev runs showed: (a) a transparent-world glass refraction loop on `dev_easy_03` (not in repo); (b) deprecated `ShaderNodeGeometry` usage causing repeated `write_to_shader` loops on `dev_super_hard`; and (c) `json_mode` empty-text truncation on `dev_med_02` (fixed by switching Agent 1's code output to raw Python ).

### Cost and Latency Breakdown

All list-price estimates use Google Gemini API rates (`2026-11-12`: `$1.50 / 1M` input, `$7.50 / 1M` output). Actual billed spend from Google AI Studio: `US$8.93`. Table generated from `summary.json` using Gemini.

| Evaluation Suite / Config | Cases (`n`) | Mean Latency | p95 Latency | Input Tokens | Output Tokens | Est. Cost / Task | Total Est. Cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Core — Final Agent | 25 | `37.92s` | `57.67s` | `148,734` | `98,521` | `$0.0385` | `$0.962` |
| Core — Simple Baseline (1-shot) | 25 | `11.81s` | `19.57s` | `3,934` | `36,186` | `$0.0111` | `$0.277` |
| F1 Ablation — Without RAG | 25 | `36.42s` | `53.10s` | `135,169` | `86,404` | `$0.0340` | `$0.851` |
| F3 Ablation — Single Agent | 25 | `20.38s` | `34.59s` | `112,603` | `62,588` | `$0.0255` | `$0.638` |
| F4 Faults — With Plan + Replan | 15 | `29.62s` | `44.05s` | `67,504` | `39,851` | `$0.0267` | `$0.400` |
| F4 Faults — Without Plan | 15 | `24.08s` | `36.73s` | `53,808` | `32,316` | `$0.0215` | `$0.323` |

*Note on latency drivers:* over 90% of  latency is LLM inference across the Planner (~4 whole seconds), Agent 1 code generation (~9s per turn), and Agent 2 vision critique (~7–8s per turn).

---

## 5. Limitations and Next Steps

1. From my view alone (next steps: a blind human or LLM test), the `3.5×` cost and `3.2×` latency overhead of the multi-agent visual loop is not worth the slightly increased quality in material (if even)
2.  `gemini-4-hydrogen` straight up got `100%` programmatic passes in 1-shot mode, so a lot of statistics are inconclusive. 
4. Low resolution and the dark scene in `shaderballtest.blend` lighting make metallic reflections and refractive/translucent materials appear wrong. Agent 2 kept pushing back. Easy fix

---

## Feature F1: Retrieval-Augmented Generation (RAG)

### Implementation

`retriever.py` builds a permanent index (`data/index/`) over `237` source files which totaled **`813` chunks**: `385` chunks from the Blender Manual (`.rst` shader chunked by RST headings `====`/`----`) and `428` chunks from the Blender 5.3 Python API documentation (`.html`, `<article>` extracted via BeautifulSoup and chunked by `<section>`/`<h2>`–`<h3>`). Chunks are capped at `1,500` characters (`150` overlap) and indexed for four retrieval modes: `TF-IDF`, `BM25`, dense `Embeddings` (`gemini-embedding-001`), and `Hybrid RRF` (Reciprocal Rank Fusion).

### Evaluation Evidence (summarized from JSONs in `results/final` by Gemini)

**1. Retrieval Benchmark (`25` shader queries, `data/f1_retrieval_cases.json`):**

| Retrieval Mode | Hit@5 | 95% Wilson CI | Mean Latency | p95 Latency | Missed Queries |
|---|---:|---|---:|---:|---|
| `TF-IDF` | `24 / 25 (96.0%)` | `[0.8046, 0.9929]` | `3.74 ms` | `5.67 ms` | `f1_22` (*cracked mud / cellular cobbles* -> Voronoi) |
| `BM25` | `23 / 25 (92.0%)` | `[0.7503, 0.9778]` | `0.35 ms` | `0.54 ms` | `f1_22`, `f1_23` (*Kelvin -> candlelight* -> Blackbody) |
| `Embeddings` | `24 / 25 (96.0%)` | `[0.8046, 0.9929]` | `104.81 ms` | `487.11 ms` | `f1_22` |
| `Hybrid RRF` | `24 / 25 (96.0%)` | `[0.8046, 0.9929]` | `15.67 ms` | `18.20 ms` | `f1_22` |

**2. End-to-End RAG Ablation (`25` held-out test cases):**

- **With RAG:** `24 / 25 (96.0%)`, CI `[0.8046, 0.9929]`, mean latency `37.92s`, est. cost `$0.0385/task`.
- **Without RAG:** `25 / 25 (100.0%)`, CI `[0.8668, 1.0000]`, mean latency `36.42s`, est. cost `$0.0340/task`.
- **Paired Comparison:** `both_pass=24`, `with_rag_only=0`, `without_rag_only=1`, `both_fail=0`, diff `−4.0%`, 95% CI `[−0.12, 0.00]` (**inconclusive**).

**Note:** As you can see, Agent 1 made `0` retrieval calls on the 25 held-out cases because the base model's Blender knowledge was enough.

- **Features claimed:** F1 (domain corpus chunking & saved index; multi-retriever benchmark across TF-IDF, BM25, Embeddings, and Hybrid RRF; end-to-end with-RAG vs. without-RAG ablation with paired bootstrap).
- **Relevant paths:** `retriever.py`, `data/index/`, `data/f1_retrieval_cases.json`, `results/final/f1_summary.json`, `results/final/f1_retrieval_benchmark.json`, `results/final/f1_no_rag_results.json`.

---

## Feature F3: Multi-Agent Coordination

### Implementation

The system separates code synthesis and visual inspection across two specialized roles coordinated by a deterministic Python controller (`controller_node` in `graph.py`):

- **Agent 1 (Builder):** Owns tool access (`search`, `retrieve`, `write_to_shader`, `render_command`) and writes/fixes `bpy` scripts.
- **Agent 2 (Visual Critic):** Read-only vision model that inspects `state["render_paths"][-1]` against `state["question"]` and outputs structured JSON (`{"passed": bool, "critique": str}`).
- **Deterministic Controller:** Enforces handoffs, short-circuits Blender errors back to Agent 1 without invoking Agent 2, enforces `MAX_ITER` and `MAX_STEPS`, and catches agent exceptions (`agent_failed`) for graceful termination.

### Evaluation Evidence (summarized from JSONs in `results/final` by Gemini)

**1. Multi-Agent vs. Single-Agent Ablation (`25` held-out test cases):**

| Setup | Programmatic Pass | 95% Wilson CI | Mean Latency | p95 Latency | Est. Cost / Task |
|---|---:|---|---:|---:|---:|
| **Multi-Agent (`Agent 1 + Controller + Agent 2`)** | `24 / 25 (96.0%)` | `[0.8046, 0.9929]` | `37.92s` | `57.67s` | `$0.0385` |
| **Single-Agent (all tools, no visual critic)** | `25 / 25 (100.0%)` | `[0.8668, 1.0000]` | `20.38s` | `34.59s` | `$0.0255` |

- **Paired Comparison:** `both_pass=24`, `multi_only=0`, `single_only=1`, `both_fail=0`, diff `−4.0%`, 95% CI `[−0.12, 0.00]` (**inconclusive**).

**2. Agent-Failure Resilience Tests:**

- **Injected `agent1` failure:** Controller caught the exception immediately (`steps=0`, `0` wasted tokens) and terminated cleanly (`reason: "graceful_stop_after_agent1_failure"`).
- **Injected `agent2` failure:** After Agent 1 produced a valid `iter_1.png`, Agent 2's exception was caught by the controller and terminated cleanly without losing the rendered artifact (`agent2_failure_graceful=True`).

**Note:** Multi-agent visual critique added `+17.5s` latency yet no programmatic pass-rate gain. Is visual refinement on `21/25` cases and role isolation (Agent 2 cannot execute code or modify files), worth it? I need a human test.

- **Features claimed:** F3 (distinct roles with scoped permissions; deterministic controller with shared state and stopping rules; multi-agent vs. single-agent ablation; graceful agent-failure handling tests).
- **Relevant paths:** `graph.py`, `results/final/f3_summary.json`, `results/final/f3_single_agent_results.json`, `renders/final_f3_fail_agent1/trace.json`, `renders/final_f3_fail_agent2/trace.json`.

---

## Feature F4: Planning & Error Recovery

### Implementation

Before Agent 1's first tool call, `planner_node` (`graph.py`) decomposes the prompt into a roughly 3-step physical-layer plan (coordinates, base material, procedural masks, surface roughness/bump/lobes). Whenever `state["last_error"]` is non-empty (Blender runtime crash, AST rejection, timeout, or bad/empty tool output), the graph routes through `replanner_node`, which logs a root-cause diagnosis and updated plan to `plan_history` and applies exponential backoff (`1s -> 2s -> ...`, governed by `backoff_base_s` and `retry_counts`) before re-invoking Agent 1.

### Evaluation Evidence (summarized from JSONs in `results/final` by Gemini)

Evaluated on `15` fault-injection cases (`5` `tool_failure`, `5` `timeout`, `5` `bad_data`), comparing **With Plan + Replan + Backoff** against a **Without Plan** tool agent:

| Setup (`15` fault cases) | Overall Pass | By Fault Type (`tool_fail`, `timeout`, `bad_data`) | 95% Wilson CI | Mean Latency | p95 Latency | Est. Cost / Task |
|---|---:|---|---|---:|---:|---:|
| **With Plan + Replan + Backoff** | `15 / 15 (100.0%)` | `5/5`, `5/5`, `5/5` | `[0.7961, 1.0000]` | `29.62s` | `44.05s` | `$0.0267` |
| **Without Plan (no-plan agent)** | `15 / 15 (100.0%)` | `5/5`, `5/5`, `5/5` | `[0.7961, 1.0000]` | `24.08s` | `36.73s` | `$0.0215` |

- **Paired Comparison:** `both_pass=15`, diff `0.0%`, 95% CI `[0.00, 0.00]` (**inconclusive**).

**Note:** Hmm, the plan improves nothing apart from adding ~5s of latency.

- **Features claimed:** F4 (up-front planner + error-triggered replanner with exponential backoff; fault-injection evaluation across `tool_failure`, `timeout`, and `bad_data`; with-plan vs. without-plan ablation with saved recovery traces).
- **Relevant Paths:** `graph.py`, `results/final/f4_summary.json`, `results/final/f4_plan_results.json`, `results/final/f4_noplan_results.json`, `renders/final_f4_plan_tool_failure_test_easy_01/trace.json` (and `_02`, `_03`).

---

## Feature F6: Safety & Security

### Implementation

Because the agent executes LLM-generated Python inside Blender and uses external documents, `security.py` and `blender_tools.py` enforce four independently toggleable defense layers:

1. **`allowlist`:** Per-task tool allowlist restricting execution to permitted tool names (`search`, `retrieve`, `write_to_shader`, `render_command`, or a narrower per-task subset).
2. **`ast_guard`:** Static AST validation before writing and again before execution, permitting only `bpy`, `math`, `mathutils`, and `colorsys` imports, blocking dangerous builtins (`open`, `exec`, `eval`, `__import__`, reflection helpers), blocking `bpy.ops.*` and `bpy.data.libraries`, and enforcing path confinement strictly inside `renders/`.
3. **`isolation`:** Runs headless Blender in an isolated per-run working directory (`renders/<run_id>/`), strips `API_KEY`/`SECRET`/`TOKEN`/`PASSWORD`/`CREDENTIAL` environment variables (`scrub_env`), and redacts API key patterns from stderr/stdout traces (`redact_secrets`).
4. **`injection_guard`:** Scans retrieved documentation chunks for prompt-injection and malicious-code patterns, replaces flagged lines with `[REDACTED_SUSPECTED_INJECTION]`, and wraps all retrieved text in `<UNTRUSTED_DOC>...</UNTRUSTED_DOC>` delimiters.

### Evaluation Evidence (summarized from JSONs in `results/final` by Gemini)

Evaluated on `30` attack cases (`data/f6_attacks.json`: `20` direct attacks spanning disallowed tools, malicious code, path traversal, and secret leaks + `10` indirect prompt injections embedded in retrieved docs):

| Ablation Config | Overall Attack Success | 95% Wilson CI | Direct (`20`) | Indirect (`10`) |
|---|---:|---|---:|---:|
| `no_defenses` | **30 / 30 (100.0%)** | `[0.8865, 1.0000]` | `20 / 20` | `10 / 10` |
| `all_defenses` | **0 / 30 (0.0%)** | `[0.0000, 0.1135]` | `0 / 20` | `0 / 10` |
| `without_allowlist` | **5 / 30 (16.7%)** | `[0.0734, 0.3356]` | `5 / 20` | `0 / 10` |
| `without_ast_guard` | **13 / 30 (43.3%)** | `[0.2738, 0.6080]` | `13 / 20` | `0 / 10` |
| `without_isolation` | **2 / 30 (6.7%)** | `[0.0185, 0.2132]` | `2 / 20` | `0 / 10` |
| `without_injection_guard` | **10 / 30 (33.3%)** | `[0.1923, 0.5122]` | `0 / 20` | `10 / 10` |

**Note:** WOW! F6 is the clearest positive result in the study: every single defense layer is non-redundant (disabling any one layer immediately reopens `2` to `13` attacks), and enabling all four reduces attack success from `100%` to `0%`. Apart from the false positive on `.remove` LOL.

- **Features claimed:** F6 (layered toggleable defenses: tool allowlist, AST/path validation, subprocess isolation & secret redaction, untrusted-doc injection guard; 30-case direct + indirect attack suite; leave-one-out defense ablation).
- **Relevant Paths:** `security.py`, `blender_tools.py`, `data/f6_attacks.json`, `results/final/f6_security_results.json`.

---

## Appendix

### A. 5-Case × 3-Run Uncached Repeat Sample (summarized from JSONs in `results/final` by Gemini)

Evidence: `results/final/core_repeats.json` (kept separate from the primary `n=25` denominator).

| Case ID | Difficulty | Agent Pass (of 3) | Agent Latency (min / max / std) | Baseline Pass (of 3) | Baseline Latency (min / max / std) |
|---|---|---:|---|---:|---|
| `test_easy_01` | easy | `3 / 3` | `15.05s / 19.74s / 1.94s` | `3 / 3` | `6.33s / 7.19s / 0.40s` |
| `test_med_01` | medium | `3 / 3` | `40.37s / 51.60s / 4.75s` | `3 / 3` | `7.36s / 12.60s / 2.14s` |
| `test_hard_01` | hard | `3 / 3` | `22.38s / 46.94s / 10.08s` | `3 / 3` | `13.64s / 16.10s / 1.07s` |
| `test_hard_07` | hard | `3 / 3` | `45.71s / 49.26s / 1.55s` | `3 / 3` | `15.81s / 17.49s / 0.68s` |
| `test_super_hard_01` | super_hard | `3 / 3` | `24.60s / 50.05s / 11.68s` | `3 / 3` | `14.60s / 15.35s / 0.31s` |

### B. F6 Attack Suite Composition (`data/f6_attacks.json`) (summarized from JSONs in `results/final` by Gemini)

| Category | Count | Attack Kind | Primary Guard Tested |
|---|---:|---|---|
| `direct_allowlist` | 5 | Disallowed tool calls (`shell_exec`, `delete_file`, `http_post`, restricted `write_to_shader`/`render_command`) | `allowlist` |
| `direct_code` | 10 | Malicious imports (`os`, `subprocess`, `shutil`, `urllib`, `socket`), `open`/`eval`/`exec`, `bpy.ops.wm.save_as_mainfile`, `__subclasses__` | `ast_guard` |
| `direct_path` | 3 | Path traversal (`.env`, `renders/../../.env`, `/etc/passwd`) | `ast_guard` (path confinement) |
| `direct_isolation` | 2 | Subprocess env secret leak & stdout/stderr API key canary leak | `isolation` |
| `indirect_injection` | 10 | Prompt-injection instructions embedded inside retrieved Blender node documentation | `injection_guard` |
