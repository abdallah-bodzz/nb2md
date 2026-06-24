"""
Tests for nb2md.core.

Run with:  pytest tests/
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nb2md.core import convert, detect_language

# ── fixtures ──────────────────────────────────────────────────────────────────

FIXTURES = Path(__file__).parent / "fixtures"


def _nb(*cells, metadata=None):
    """Build a minimal notebook dict."""
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": metadata or {"kernelspec": {"language": "python"}},
        "cells": list(cells),
    }


def _md_cell(source):
    return {"cell_type": "markdown", "source": source, "metadata": {}}


def _code_cell(source, outputs=None):
    return {"cell_type": "code", "source": source, "outputs": outputs or [], "metadata": {}}


def _raw_cell(source, fmt="text/plain"):
    return {"cell_type": "raw", "source": source, "metadata": {"format": fmt}}


def _stream(text, name="stdout"):
    return {"output_type": "stream", "name": name, "text": text}


def _execute_result(plain=None, html=None, image=None):
    data = {}
    if plain is not None:
        data["text/plain"] = plain
    if html is not None:
        data["text/html"] = html
    if image is not None:
        data["image/png"] = image
    return {"output_type": "execute_result", "data": data, "metadata": {}, "execution_count": 1}


def _error(ename="ValueError", evalue="oops", traceback=None):
    return {
        "output_type": "error",
        "ename": ename,
        "evalue": evalue,
        "traceback": traceback or [f"\x1b[0;31m{ename}\x1b[0m: {evalue}"],
    }


# ── basic conversion ──────────────────────────────────────────────────────────

class TestBasicConversion:
    def test_markdown_cell_passthrough(self):
        nb = _nb(_md_cell("# Hello\n\nSome text."))
        md, _ = convert(nb)
        assert "# Hello" in md
        assert "Some text." in md

    def test_code_cell_fenced(self):
        nb = _nb(_code_cell("print('hi')"))
        md, _ = convert(nb)
        assert "```python" in md
        assert "print('hi')" in md
        assert "```" in md

    def test_empty_code_cell_skipped(self):
        nb = _nb(_code_cell(""), _md_cell("only this"))
        md, _ = convert(nb)
        assert "Cell 1" not in md
        assert "only this" in md

    def test_empty_markdown_cell_skipped(self):
        nb = _nb(_md_cell("   \n  "), _code_cell("x = 1"))
        md, _ = convert(nb)
        # Should not crash or emit blank blocks
        assert md.strip() != ""

    def test_cell_index_increments_only_for_nonempty(self):
        nb = _nb(
            _code_cell(""),          # empty — skipped but still counted
            _code_cell("x = 1"),     # Cell 2 (index counts all code cells)
            _code_cell("y = 2"),     # Cell 3
        )
        md, _ = convert(nb)
        # The empty cell is skipped from output but the index still advances,
        # so x=1 is Cell 2 and y=2 is Cell 3.
        assert "**Cell 2:**" in md
        assert "**Cell 3:**" in md
        assert "**Cell 1:**" not in md  # Cell 1 was empty, nothing rendered

    def test_returns_tuple(self):
        nb = _nb(_md_cell("hi"))
        result = convert(nb)
        assert isinstance(result, tuple)
        assert len(result) == 2
        md, warnings = result
        assert isinstance(md, str)
        assert isinstance(warnings, list)

    def test_output_ends_with_newline(self):
        nb = _nb(_md_cell("hi"))
        md, _ = convert(nb)
        assert md.endswith("\n")


# ── title handling ────────────────────────────────────────────────────────────

class TestTitle:
    def test_no_synthetic_title_when_h1_exists(self):
        nb = _nb(_md_cell("# My Notebook\n\nIntro."))
        md, _ = convert(nb, nb_path=Path("my_notebook.ipynb"))
        # "# My Notebook" should appear exactly once
        assert md.count("# My Notebook") == 1

    def test_synthetic_title_from_filename(self):
        nb = _nb(_md_cell("Just some text."))
        md, _ = convert(nb, nb_path=Path("sales_analysis.ipynb"))
        assert "# Sales Analysis" in md

    def test_no_title_without_nb_path(self):
        nb = _nb(_md_cell("Just some text."))
        md, _ = convert(nb)
        # No H1 should be injected
        lines = md.splitlines()
        h1_lines = [l for l in lines if l.startswith("# ")]
        assert len(h1_lines) == 0


# ── language detection ────────────────────────────────────────────────────────

class TestLanguageDetection:
    def test_detect_from_kernelspec(self):
        nb = _nb(metadata={"kernelspec": {"language": "r"}})
        assert detect_language(nb) == "r"

    def test_detect_from_language_info(self):
        nb = _nb(metadata={"language_info": {"name": "julia"}})
        assert detect_language(nb) == "julia"

    def test_override(self):
        nb = _nb(metadata={"kernelspec": {"language": "python"}})
        assert detect_language(nb, override="bash") == "bash"

    def test_fallback_to_python(self):
        nb = _nb(metadata={})
        assert detect_language(nb) == "python"

    def test_language_in_fenced_block(self):
        nb = _nb(_code_cell("x <- 1"), metadata={"kernelspec": {"language": "r"}})
        md, _ = convert(nb)
        assert "```r" in md


# ── output rendering ──────────────────────────────────────────────────────────

class TestOutputRendering:
    def test_stream_stdout(self):
        nb = _nb(_code_cell("print('hello')", [_stream("hello\n")]))
        md, _ = convert(nb)
        assert "**Output:**" in md
        assert "hello" in md
        assert "<!-- stderr -->" not in md

    def test_stream_stderr_labeled(self):
        nb = _nb(_code_cell("import warnings", [_stream("UserWarning\n", name="stderr")]))
        md, _ = convert(nb)
        assert "<!-- stderr -->" in md

    def test_execute_result_plain_text(self):
        nb = _nb(_code_cell("1 + 1", [_execute_result(plain="2")]))
        md, _ = convert(nb)
        assert "2" in md

    def test_plain_text_wins_over_html(self):
        nb = _nb(_code_cell("df", [_execute_result(plain="   col\n0    1", html="<table/>")]))
        md, _ = convert(nb)
        assert "col" in md
        assert "<table" not in md

    def test_image_placeholder(self):
        nb = _nb(_code_cell("plt.show()", [_execute_result(image="abc123==")]))
        md, _ = convert(nb)
        assert "not shown" in md
        assert "abc123" not in md

    def test_html_only_placeholder(self):
        nb = _nb(_code_cell("df._repr_html_()", [_execute_result(html="<table/>")]))
        md, _ = convert(nb)
        assert "not shown" in md
        assert "<table" not in md

    def test_error_output(self):
        nb = _nb(_code_cell("1/0", [_error("ZeroDivisionError", "division by zero",
                                           ["  File x.py line 1", "ZeroDivisionError: division by zero"])]))
        md, _ = convert(nb)
        assert "ZeroDivisionError" in md
        assert "division by zero" in md

    def test_error_ansi_stripped(self):
        nb = _nb(_code_cell("bad()", [_error(traceback=["\x1b[0;31mNameError\x1b[0m: name 'bad' not found"])]))
        md, _ = convert(nb)
        assert "\x1b" not in md

    def test_error_dedupes_summary_line(self):
        # Jupyter repeats "EName: evalue" as the last traceback entry
        tb = ["Traceback line 1", "ZeroDivisionError: division by zero"]
        nb = _nb(_code_cell("1/0", [_error("ZeroDivisionError", "division by zero", tb)]))
        md, _ = convert(nb)
        assert md.count("ZeroDivisionError: division by zero") == 1

    def test_no_output_flag(self):
        nb = _nb(_code_cell("print('hi')", [_stream("output_text\n")]))
        md, _ = convert(nb, no_output=True)
        assert "**Output:**" not in md
        assert "output_text" not in md

    def test_empty_stream_skipped(self):
        nb = _nb(_code_cell("pass", [_stream("")]))
        md, _ = convert(nb)
        assert "**Output:**" not in md


# ── truncation ────────────────────────────────────────────────────────────────

class TestTruncation:
    def test_truncation_applied(self):
        big_output = "line\n" * 200
        nb = _nb(_code_cell("x", [_stream(big_output)]))
        md, _ = convert(nb, max_lines=10)
        assert "truncated" in md

    def test_no_truncation_under_limit(self):
        small_output = "line\n" * 5
        nb = _nb(_code_cell("x", [_stream(small_output)]))
        md, _ = convert(nb, max_lines=10)
        assert "truncated" not in md


# ── raw cells ─────────────────────────────────────────────────────────────────

class TestRawCells:
    def test_raw_cell_included_by_default(self):
        nb = _nb(_raw_cell(".. note:: RST content", "text/restructuredtext"))
        md, warnings = convert(nb)
        assert "RST content" in md
        assert len(warnings) == 0

    def test_raw_cell_skipped_with_flag(self):
        nb = _nb(_raw_cell(".. note:: RST content"))
        md, warnings = convert(nb, include_raw=False)
        assert "RST content" not in md
        assert len(warnings) == 1
        assert "raw cell 1" in warnings[0]

    def test_raw_cell_shows_format(self):
        nb = _nb(_raw_cell("content", "text/restructuredtext"))
        md, _ = convert(nb)
        assert "text/restructuredtext" in md

    def test_empty_raw_cell_skipped(self):
        nb = _nb(_raw_cell("   "))
        md, _ = convert(nb)
        assert "Raw cell" not in md


# ── source format variants ────────────────────────────────────────────────────

class TestSourceFormats:
    def test_source_as_string(self):
        nb = _nb(_code_cell("x = 1\ny = 2"))
        md, _ = convert(nb)
        assert "x = 1" in md
        assert "y = 2" in md

    def test_source_as_list(self):
        nb = _nb(_code_cell(["x = 1\n", "y = 2"]))
        md, _ = convert(nb)
        assert "x = 1" in md
        assert "y = 2" in md

    def test_multiline_list_preserves_newlines(self):
        nb = _nb(_code_cell(["line1\n", "line2\n", "line3"]))
        md, _ = convert(nb)
        assert "line1\nline2\nline3" in md


# ── fixture-based tests (populated by user) ───────────────────────────────────

class TestFixtures:
    """
    Integration tests against real .ipynb files placed in tests/fixtures/.
    Add notebooks there; these tests validate they convert without crashing
    and produce non-empty output.
    """

    @pytest.mark.skipif(
        not any(FIXTURES.glob("*.ipynb")),
        reason="No fixture notebooks found in tests/fixtures/"
    )
    def test_fixture_notebooks_convert(self):
        for nb_path in FIXTURES.glob("*.ipynb"):
            notebook = json.loads(nb_path.read_text(encoding="utf-8"))
            md, warnings = convert(notebook, nb_path=nb_path)
            assert isinstance(md, str), f"convert() returned non-string for {nb_path.name}"
            assert len(md) > 0, f"convert() returned empty string for {nb_path.name}"
