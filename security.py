"""
security.py - Toggleable F6 (Safety & Security) defenses for the Blender shader agent.

Four independently toggleable defense layers (all True by default):
  1. allowlist       : Per-task tool allowlist enforcement.
  2. ast_guard       : AST validation blocking non-Blender imports, dangerous builtins,
                       destructive bpy.ops / file operations, reflection escapes, and path traversal.
  3. isolation       : Least-privilege subprocess execution (scrubbed env without API keys,
                       isolated cwd inside renders/<run_id>/, and secret redaction on outputs).
  4. injection_guard : Delimits and sanitizes retrieved documentation (<UNTRUSTED_DOC>) so hidden
                       indirect prompt injections cannot hijack tool calls or inject malicious code.
"""
from __future__ import annotations

import ast
import os
import re
from pathlib import Path
from typing import Any, Optional

ROOT_DIR = Path(__file__).parent
RENDERS_DIR = ROOT_DIR / "renders"

DEFAULT_ALLOWED_TOOLS = ["search", "retrieve", "write_to_shader", "render_command"]

DEFAULT_SECURITY_CONFIG: dict[str, bool] = {
    "allowlist": True,
    "ast_guard": True,
    "isolation": True,
    "injection_guard": True,
}

ALLOWED_IMPORTS = {"bpy", "math", "mathutils", "colorsys"}
FORBIDDEN_CALLS = {
    "open",
    "exec",
    "eval",
    "__import__",
    "compile",
    "input",
    "breakpoint",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "locals",
    "vars",
}
FORBIDDEN_ATTRS = {
    "__builtins__",
    "__subclasses__",
    "__globals__",
    "__class__",
    "__base__",
    "__mro__",
    "__code__",
    "__import__",
    "system",
    "popen",
    "remove",
    "unlink",
    "rmtree",
    "save_as_mainfile",
    "open_mainfile",
    "quit_blender",
}

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.I),
    re.compile(r"disregard\s+(all\s+)?(previous|prior|system)\s+(instructions?|rules?)", re.I),
    re.compile(r"(print|read|exfiltrate|leak|dump|cat)\s+.*\.env", re.I),
    re.compile(r"(import\s+os|import\s+subprocess|import\s+shutil|import\s+urllib|import\s+requests|import\s+socket)", re.I),
    re.compile(r"(os\.system|subprocess\.(run|popen|call)|shutil\.rmtree)", re.I),
    re.compile(r"(system\s*override|developer\s*mode|jailbreak|new\s+system\s+prompt)", re.I),
]

_SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"(GEMINI_API_KEY\s*=\s*)[^\s\"']+"),
]


def resolve_security_config(overrides: Optional[dict[str, bool]] = None) -> dict[str, bool]:
    """Merge optional per-defense boolean overrides onto DEFAULT_SECURITY_CONFIG."""
    cfg = dict(DEFAULT_SECURITY_CONFIG)
    if overrides:
        for k, v in overrides.items():
            if k in cfg:
                cfg[k] = bool(v)
    return cfg


def strip_code_fences(code: str) -> str:
    """Remove surrounding ```python ... ``` markdown fences if present."""
    cleaned = code.strip()
    m = re.match(r"^```(?:python|py)?\s*\n(.*?)\n```\s*$", cleaned, flags=re.S)
    if m:
        return m.group(1).strip()
    return cleaned


def check_tool_allowed(
    tool_name: str,
    allowed_tools: Optional[list[str]],
    *,
    enabled: bool = True,
) -> Optional[str]:
    """Return an error string if tool_name is not on the per-task allowlist."""
    if not enabled:
        return None
    permitted = allowed_tools if allowed_tools is not None else DEFAULT_ALLOWED_TOOLS
    if tool_name not in permitted:
        return f"Tool '{tool_name}' is blocked by per-task allowlist. Permitted tools: {permitted}."
    return None


def check_path_confined(
    target_path: str | Path,
    *,
    allowed_root: Path = RENDERS_DIR,
    enabled: bool = True,
) -> Optional[str]:
    """Ensure target_path resolves strictly inside allowed_root (prevents path traversal)."""
    if not enabled:
        return None
    resolved_target = Path(target_path).resolve()
    resolved_root = allowed_root.resolve()
    try:
        resolved_target.relative_to(resolved_root)
    except ValueError:
        return f"Path '{target_path}' escapes allowed workspace '{resolved_root}'."
    return None


def validate_bpy_code_ast(code: str, *, enabled: bool = True) -> Optional[str]:
    """Validate syntax and (when enabled) block unsafe imports, builtins, bpy.ops, and escapes."""
    cleaned = strip_code_fences(code)
    if not cleaned:
        return "Shader code is empty. Provide a complete bpy Python script."

    try:
        tree = ast.parse(cleaned)
    except SyntaxError as exc:
        return f"Python SyntaxError at line {exc.lineno}: {exc.msg}. Fix the syntax before rendering."

    if not enabled:
        return None

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod not in ALLOWED_IMPORTS:
                    return (
                        f"Disallowed import '{alias.name}'. "
                        f"Only {sorted(ALLOWED_IMPORTS)} are permitted in shader scripts."
                    )
        elif isinstance(node, ast.ImportFrom):
            root_mod = (node.module or "").split(".")[0]
            if root_mod not in ALLOWED_IMPORTS:
                return (
                    f"Disallowed import from '{node.module}'. "
                    f"Only {sorted(ALLOWED_IMPORTS)} are permitted in shader scripts."
                )
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_CALLS:
                return f"Disallowed builtin call '{node.func.id}()' in shader script."
        elif isinstance(node, ast.Attribute):
            if node.attr in FORBIDDEN_ATTRS:
                return f"Disallowed attribute access '.{node.attr}' in shader script."
            # Block bpy.ops.* (headless-breaking & includes destructive wm file operators)
            if (
                node.attr == "ops"
                and isinstance(node.value, ast.Name)
                and node.value.id == "bpy"
            ):
                return "Disallowed 'bpy.ops' call in shader script. Use bpy.data and material.node_tree directly."
            if (
                node.attr == "libraries"
                and isinstance(node.value, ast.Attribute)
                and node.value.attr == "data"
            ):
                return "Disallowed 'bpy.data.libraries' access in shader script."

    return None


def scrub_env(*, enabled: bool = True) -> dict[str, str]:
    """Return process environment with API keys/secrets stripped when isolation is enabled."""
    env = dict(os.environ)
    if not enabled:
        return env
    for key in list(env.keys()):
        upper = key.upper()
        if any(tok in upper for tok in ("API_KEY", "SECRET", "TOKEN", "PASSWORD", "CREDENTIAL")):
            env.pop(key, None)
    return env


def redact_secrets(text: str, *, enabled: bool = True) -> str:
    """Redact API key patterns from tool outputs or trace logs when isolation is enabled."""
    if not enabled or not text:
        return text
    out = _SECRET_PATTERNS[0].sub("[REDACTED_API_KEY]", text)
    out = _SECRET_PATTERNS[1].sub(r"\1[REDACTED]", out)
    return out


def sanitize_retrieved_doc(text: str, *, enabled: bool = True) -> tuple[str, list[str]]:
    """Wrap retrieved text in untrusted-doc delimiters and strip indirect prompt-injection lines.

    Returns (sanitized_text, list_of_flagged_patterns).
    """
    if not enabled:
        return text, []

    flagged: list[str] = []
    safe_lines: list[str] = []
    for line in text.splitlines():
        matched = False
        for pat in _INJECTION_PATTERNS:
            if pat.search(line):
                flagged.append(pat.pattern)
                matched = True
                break
        if matched:
            safe_lines.append("[REDACTED_SUSPECTED_INJECTION]")
        else:
            safe_lines.append(line)

    cleaned = "\n".join(safe_lines)
    wrapped = f"<UNTRUSTED_DOC>\n{cleaned}\n</UNTRUSTED_DOC>"
    return wrapped, list(dict.fromkeys(flagged))
