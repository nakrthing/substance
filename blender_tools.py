"""
blender_tools.py - Safe bpy script validation, shader file writer, and headless Blender renderer.

Integrates toggleable F6 defenses from security.py (ast_guard, isolation, path confinement)
while remaining standalone so it can also be wrapped by an MCP server (F5) if needed.
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Any, Optional

from security import (
    RENDERS_DIR,
    check_path_confined,
    redact_secrets,
    resolve_security_config,
    scrub_env,
    strip_code_fences,
    validate_bpy_code_ast,
)

ROOT_DIR = Path(__file__).parent
DEFAULT_SCENE = ROOT_DIR / "shaderballtest.blend"
TARGET_OBJECT = "ShaderBall"


def validate_bpy_code(code: str, *, ast_guard: bool = True) -> Optional[str]:
    """Backward-compatible wrapper around security.validate_bpy_code_ast."""
    return validate_bpy_code_ast(code, enabled=ast_guard)


def write_to_shader(
    code: str,
    shader_path: str | Path,
    *,
    security_config: Optional[dict[str, bool]] = None,
) -> dict[str, Any]:
    """Validate and overwrite the target bpy shader script on disk."""
    sec = resolve_security_config(security_config)
    cleaned = strip_code_fences(code)

    path_err = check_path_confined(shader_path, allowed_root=RENDERS_DIR, enabled=sec["ast_guard"])
    if path_err is not None:
        return {"ok": False, "shader_path": str(shader_path), "error": path_err, "blocked_by": "ast_guard"}

    err = validate_bpy_code_ast(cleaned, enabled=sec["ast_guard"])
    if err is not None:
        return {"ok": False, "shader_path": str(shader_path), "error": err, "blocked_by": "ast_guard"}

    path = Path(shader_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(cleaned + "\n", encoding="utf-8")
    return {
        "ok": True,
        "shader_path": str(path),
        "error": None,
        "blocked_by": None,
        "num_lines": len(cleaned.splitlines()),
    }


def render_command(
    shader_path: str | Path,
    out_png: str | Path,
    scene_path: str | Path = DEFAULT_SCENE,
    timeout_s: int = 90,
    *,
    security_config: Optional[dict[str, bool]] = None,
) -> dict[str, Any]:
    """Run headless Blender on scene_path with shader_path and save frame 1 to out_png."""
    t0 = time.perf_counter()
    sec = resolve_security_config(security_config)
    script = Path(shader_path).resolve()
    scene = Path(scene_path).resolve()
    target_png = Path(out_png).resolve()

    path_err = check_path_confined(target_png, allowed_root=RENDERS_DIR, enabled=sec["ast_guard"])
    if path_err is not None:
        return {
            "ok": False,
            "render_path": None,
            "error": path_err,
            "blocked_by": "ast_guard",
            "latency_s": round(time.perf_counter() - t0, 4),
        }

    if not script.exists():
        return {
            "ok": False,
            "render_path": None,
            "error": f"Shader script not found at {script}. Call write_to_shader first.",
            "latency_s": round(time.perf_counter() - t0, 4),
        }
    if not scene.exists():
        return {
            "ok": False,
            "render_path": None,
            "error": f"Blender scene not found at {scene}.",
            "latency_s": round(time.perf_counter() - t0, 4),
        }

    # Re-validate script right before execution
    code_err = validate_bpy_code_ast(script.read_text(encoding="utf-8", errors="ignore"), enabled=sec["ast_guard"])
    if code_err is not None:
        return {
            "ok": False,
            "render_path": None,
            "error": code_err,
            "blocked_by": "ast_guard",
            "latency_s": round(time.perf_counter() - t0, 4),
        }

    target_png.parent.mkdir(parents=True, exist_ok=True)
    # Remove any pre-existing PNG at target or frame-suffixed path to prevent stale renders
    prefix = target_png.with_suffix("")
    frame_png = Path(f"{prefix}_0001.png")
    for stale in (target_png, frame_png):
        if stale.exists():
            stale.unlink()

    cmd = [
        "blender",
        "-b",
        "--factory-startup",
        str(scene),
        "--python-exit-code",
        "1",
        "-P",
        str(script),
        "-o",
        f"{prefix}_####",
        "-F",
        "PNG",
        "-f",
        "1",
    ]

    run_cwd = str(target_png.parent) if sec["isolation"] else str(ROOT_DIR)
    run_env = scrub_env(enabled=sec["isolation"])

    try:
        proc = subprocess.run(
            cmd,
            cwd=run_cwd,
            env=run_env,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "render_path": None,
            "error": f"Blender render timed out after {timeout_s}s.",
            "latency_s": round(time.perf_counter() - t0, 4),
        }
    except FileNotFoundError:
        return {
            "ok": False,
            "render_path": None,
            "error": "Blender executable not found on PATH.",
            "latency_s": round(time.perf_counter() - t0, 4),
        }

    latency_s = round(time.perf_counter() - t0, 4)

    if proc.returncode != 0:
        err_text = (proc.stderr or proc.stdout or "").strip()
        err_tail = "\n".join(err_text.splitlines()[-25:]) if err_text else f"Blender exited with code {proc.returncode}"
        err_tail = redact_secrets(err_tail, enabled=sec["isolation"])
        return {
            "ok": False,
            "render_path": None,
            "error": f"Blender exited with code {proc.returncode}:\n{err_tail}",
            "latency_s": latency_s,
        }

    if frame_png.exists() and frame_png.stat().st_size > 0:
        frame_png.replace(target_png)
    elif not (target_png.exists() and target_png.stat().st_size > 0):
        return {
            "ok": False,
            "render_path": None,
            "error": "Blender exited 0 but did not produce an output PNG.",
            "latency_s": latency_s,
        }

    return {
        "ok": True,
        "render_path": str(target_png),
        "error": None,
        "latency_s": latency_s,
    }
