"""
nb2md.core — Notebook-to-Markdown conversion engine.

Public API:
    convert(notebook, ...)  → (str, list[str])
    detect_language(notebook, override) → str
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

__all__ = ["convert", "detect_language"]

# ── constants ─────────────────────────────────────────────────────────────────
DEFAULT_MAX_OUTPUT_LINES = 50
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[mKHF]")

_TRUNCATION_NOTICE  = "... [truncated] ..."
_IMAGE_PLACEHOLDER  = "[plot/image — not shown]"
_HTML_PLACEHOLDER   = "[html output — not shown]"
_WIDGET_PLACEHOLDER = "[widget — not shown]"
# ─────────────────────────────────────────────────────────────────────────────


# ── source helpers ────────────────────────────────────────────────────────────

def _join_source(src: str | list) -> str:
    """
    Notebook spec: source is a string OR a list of strings where every element
    except the last already carries its own trailing newline.
    "".join() is correct; "\n".join() would double-space every line.
    """
    return src if isinstance(src, str) else "".join(src)


def _join_multiline(val: str | list) -> str:
    """Same pattern for output text fields."""
    return val if isinstance(val, str) else "".join(val)


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def _is_empty(text: str) -> bool:
    return not text.strip()


def _truncate_lines(lines: list[str], max_lines: int) -> str:
    if len(lines) <= max_lines:
        return "".join(lines)
    half = max_lines // 2
    head = "".join(lines[:half]).rstrip()
    tail = "".join(lines[-half:]).rstrip()
    return f"{head}\n{_TRUNCATION_NOTICE}\n{tail}"


# ── metadata ──────────────────────────────────────────────────────────────────

def detect_language(notebook: dict, override: Optional[str] = None) -> str:
    """
    Return the notebook's kernel language (e.g. 'python', 'r', 'julia').
    Falls back to 'python' if nothing can be determined.
    """
    if override:
        return override
    meta = notebook.get("metadata", {})
    for path in (("kernelspec", "language"), ("language_info", "name")):
        node = meta
        for key in path:
            node = node.get(key, {}) if isinstance(node, dict) else {}
        if isinstance(node, str) and node:
            return node
    return "python"


def _extract_title(notebook: dict, nb_path: Optional[Path]) -> Optional[str]:
    """
    Best-effort title for a synthetic H1 header:
      1. First H1 heading found in any markdown cell.
      2. Notebook filename stem, humanised.
    Returns None only if we have nothing at all.
    Never emits a title if the notebook already has an H1 in a markdown cell
    (caller's responsibility to check _has_h1 first).
    """
    for cell in notebook.get("cells", []):
        if cell.get("cell_type") == "markdown":
            for line in _join_source(cell.get("source", "")).splitlines():
                line = line.strip()
                if line.startswith("# "):
                    return line[2:].strip()
    if nb_path:
        return nb_path.stem.replace("_", " ").replace("-", " ").title()
    return None


def _has_h1(notebook: dict) -> bool:
    """True if any markdown cell already contains an H1 heading."""
    return any(
        any(ln.strip().startswith("# ")
            for ln in _join_source(c.get("source", "")).splitlines())
        for c in notebook.get("cells", [])
        if c.get("cell_type") == "markdown"
    )


# ── output rendering ──────────────────────────────────────────────────────────

def _render_output(output: dict, max_lines: int) -> Optional[str]:
    """
    Render one cell output as a Markdown snippet.
    Returns None when the output carries nothing useful for an LLM.
    """
    otype = output.get("output_type", "")

    # stream: print() / sys.stderr / tqdm / logging
    if otype == "stream":
        raw = _join_multiline(output.get("text", ""))
        if _is_empty(raw):
            return None
        lines  = raw.splitlines(keepends=True)
        body   = _truncate_lines(lines, max_lines).rstrip()
        prefix = "<!-- stderr -->\n" if output.get("name") == "stderr" else ""
        return f"{prefix}```\n{body}\n```"

    # rich display: DataFrames, plots, widgets, etc.
    if otype in ("execute_result", "display_data"):
        data = output.get("data", {})

        if "application/vnd.jupyter.widget-view+json" in data:
            return f"*{_WIDGET_PLACEHOLDER}*"

        # text/plain first — most LLM-useful representation
        plain = _join_multiline(data.get("text/plain", ""))
        if not _is_empty(plain):
            lines = plain.splitlines(keepends=True)
            body  = _truncate_lines(lines, max_lines).rstrip()
            return f"```\n{body}\n```"

        if any(k.startswith("image/") for k in data):
            return f"*{_IMAGE_PLACEHOLDER}*"

        if "text/html" in data:
            return f"*{_HTML_PLACEHOLDER}*"

        return None

    # runtime error + traceback
    if otype == "error":
        ename  = output.get("ename", "Error")
        evalue = output.get("evalue", "")
        tb     = [_strip_ansi(ln) for ln in output.get("traceback", [])]

        # Jupyter appends "EName: evalue" as the final traceback line — dedupe it
        summary = f"{ename}: {evalue}"
        if tb and _strip_ansi(tb[-1]).strip() == summary.strip():
            tb = tb[:-1]

        if len(tb) > max_lines:
            half = max_lines // 2
            tb   = tb[:half] + [_TRUNCATION_NOTICE] + tb[-half:]

        tb_block = ("\n" + "\n".join(tb).rstrip()) if tb else ""
        return f"```\n{summary}{tb_block}\n```"

    return None


# ── cell rendering ────────────────────────────────────────────────────────────

def _render_code_cell(
    cell: dict,
    index: int,
    language: str,
    no_output: bool,
    max_lines: int,
) -> str:
    src = _join_source(cell.get("source", "")).rstrip()
    if _is_empty(src):
        return ""

    lines = [f"**Cell {index}:**", f"```{language}", src, "```"]

    if not no_output:
        rendered_outputs = [
            r for o in cell.get("outputs", [])
            if (r := _render_output(o, max_lines)) is not None
        ]
        if rendered_outputs:
            lines += ["", "**Output:**"] + rendered_outputs

    return "\n".join(lines)


def _render_raw_cell(cell: dict, index: int) -> str:
    """
    Keep raw cells — they often contain RST, config, or nbformat directives.
    Label them clearly so an LLM reader understands what they are.
    """
    src = _join_source(cell.get("source", "")).rstrip()
    if _is_empty(src):
        return ""
    fmt = cell.get("metadata", {}).get("format", "text/plain")
    return f"**Raw cell {index}** (`{fmt}`):\n```\n{src}\n```"


# ── public API ────────────────────────────────────────────────────────────────

def convert(
    notebook: dict,
    *,
    no_output: bool = False,
    max_lines: int = DEFAULT_MAX_OUTPUT_LINES,
    lang: Optional[str] = None,
    nb_path: Optional[Path] = None,
    include_raw: bool = True,
) -> tuple[str, list[str]]:
    """
    Convert a parsed notebook dict to a lean Markdown string.

    Args:
        notebook:    Parsed .ipynb JSON (from ``json.loads``).
        no_output:   Omit all cell outputs when True.
        max_lines:   Max output lines per block before truncation.
        lang:        Override the auto-detected code language tag.
        nb_path:     Source path — used for title extraction only.
        include_raw: Include raw cells when True (default). Pass False to skip.

    Returns:
        A ``(markdown_str, warnings)`` tuple.
        ``warnings`` is a list of human-readable strings for anything skipped
        or worth flagging; it is always a list (may be empty).
    """
    language = detect_language(notebook, lang)
    cells    = notebook.get("cells", [])
    parts: list[str] = []
    warnings: list[str] = []

    # Emit a synthetic title only when the notebook doesn't already have an H1
    if not _has_h1(notebook):
        title = _extract_title(notebook, nb_path)
        if title:
            parts.append(f"# {title}")

    code_idx = 0
    raw_idx  = 0

    for cell in cells:
        ctype = cell.get("cell_type", "")
        src   = _join_source(cell.get("source", ""))

        if ctype == "markdown":
            if not _is_empty(src):
                parts.append(src.rstrip())

        elif ctype == "code":
            code_idx += 1
            rendered = _render_code_cell(cell, code_idx, language, no_output, max_lines)
            if rendered:
                parts.append(rendered)

        elif ctype == "raw":
            raw_idx += 1
            if include_raw:
                rendered = _render_raw_cell(cell, raw_idx)
                if rendered:
                    parts.append(rendered)
            else:
                warnings.append(f"raw cell {raw_idx} skipped (include_raw=False)")

        # future/unknown cell types: skip silently

    return "\n\n".join(parts).rstrip() + "\n", warnings
