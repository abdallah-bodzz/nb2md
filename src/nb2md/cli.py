"""
nb2md.cli — Command-line interface.

Installed as the ``nb2md`` console script via pyproject.toml.
Also callable programmatically: ``from nb2md.cli import main; main(["nb.ipynb"])``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from .core import DEFAULT_MAX_OUTPUT_LINES, convert


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="nb2md",
        description="Convert .ipynb → lean Markdown for AI chat consumption.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  nb2md notebook.ipynb                  # writes notebook.md next to the source
  nb2md notebook.ipynb -o clean.md      # custom output path
  nb2md notebook.ipynb --no-output      # code + markdown only, no outputs
  nb2md notebook.ipynb --max-lines 20   # tighter output truncation
  nb2md notebook.ipynb --stdout | pbcopy  # pipe to clipboard
  nb2md notebook.ipynb -q               # suppress stats (good for scripts)
""",
    )
    p.add_argument("notebook",
                   help="Path to the .ipynb file")
    p.add_argument("-o", "--output",
                   help="Output .md path (default: <notebook>.md)")
    p.add_argument("--no-output", action="store_true",
                   help="Omit all cell outputs")
    p.add_argument("--no-raw", action="store_true",
                   help="Skip raw cells entirely")
    p.add_argument("--max-lines", type=int, default=DEFAULT_MAX_OUTPUT_LINES,
                   metavar="N",
                   help=f"Max output lines before truncation (default: {DEFAULT_MAX_OUTPUT_LINES})")
    p.add_argument("--lang",
                   help="Override code language in fenced blocks (default: auto-detect)")
    p.add_argument("--stdout", action="store_true",
                   help="Print to stdout instead of writing a file")
    p.add_argument("-q", "--quiet", action="store_true",
                   help="Suppress stats output")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    """Entry point. Returns an exit code (0 = success)."""
    args    = _build_parser().parse_args(argv)
    nb_path = Path(args.notebook).expanduser().resolve()

    if not nb_path.exists():
        print(f"nb2md: error: file not found: {nb_path}", file=sys.stderr)
        return 1
    if nb_path.suffix.lower() != ".ipynb":
        print(f"nb2md: warning: '{nb_path.name}' does not look like a .ipynb file",
              file=sys.stderr)

    try:
        notebook = json.loads(nb_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"nb2md: error: invalid notebook JSON — {e}", file=sys.stderr)
        return 1

    md, warnings = convert(
        notebook,
        no_output   = args.no_output,
        max_lines   = args.max_lines,
        lang        = args.lang,
        nb_path     = nb_path,
        include_raw = not args.no_raw,
    )

    for w in warnings:
        print(f"nb2md: warning: {w}", file=sys.stderr)

    if args.stdout:
        sys.stdout.write(md)
        return 0

    out_path = Path(args.output) if args.output else nb_path.with_suffix(".md")
    out_path.write_text(md, encoding="utf-8")

    if not args.quiet:
        in_kb  = nb_path.stat().st_size  / 1024
        out_kb = out_path.stat().st_size / 1024
        pct    = (1 - out_kb / in_kb) * 100 if in_kb else 0
        cells  = len(notebook.get("cells", []))
        print(
            f"✓  {out_path.name}\n"
            f"   {in_kb:.1f} KB → {out_kb:.1f} KB  ({pct:.0f}% smaller)"
            f"   |   {cells} cells"
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
