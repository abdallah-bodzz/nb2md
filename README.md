# nb2md

> Convert Jupyter notebooks to AI-friendly Markdown — in one command.

[![PyPI](https://img.shields.io/pypi/v/nb2md)](https://pypi.org/project/nb2md/)
[![Python](https://img.shields.io/pypi/pyversions/nb2md)](https://pypi.org/project/nb2md/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-36%20passing-brightgreen)]()
[![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)]()

```
741 KB .ipynb  →  71 KB .md   (90% smaller)
```

---

## The Problem

Jupyter notebooks are JSON files bloated with base64-encoded images, HTML widgets,
cell metadata, and execution counters. Paste one into ChatGPT, Claude, or DeepSeek
and you waste most of the context window on noise the LLM can't use anyway.

`nb2md` strips everything an LLM doesn't need and keeps everything it does:
markdown prose, code, and plain-text outputs.

---

## Install

```bash
pip install nb2md
```

No dependencies. Pure stdlib. Works on Python 3.8+.

**Zero-install alternative** — clone and run directly:

```bash
git clone https://github.com/abdallah-bodzz/nb2md
python nb2md/src/nb2md/cli.py notebook.ipynb
```

---

## Usage

```bash
# Basic — writes notebook.md next to the source file
nb2md notebook.ipynb

# Custom output path
nb2md notebook.ipynb -o for_claude.md

# Code + markdown only, no outputs (smallest possible file)
nb2md notebook.ipynb --no-output

# Pipe to clipboard
nb2md notebook.ipynb --stdout | pbcopy          # macOS
nb2md notebook.ipynb --stdout | xclip           # Linux
nb2md notebook.ipynb --stdout | Set-Clipboard   # Windows

# Suppress stats — good for shell scripts and pipelines
nb2md notebook.ipynb -q
```

### All options

| Flag | Default | Description |
|---|---|---|
| `-o, --output PATH` | `<notebook>.md` | Output path |
| `--no-output` | off | Omit all cell outputs |
| `--no-raw` | off | Skip raw cells entirely |
| `--max-lines N` | `50` | Max output lines before truncation |
| `--lang LANG` | auto-detect | Override fenced block language tag |
| `--stdout` | off | Print to stdout instead of writing a file |
| `-q, --quiet` | off | Suppress stats output |

---

## What Gets Kept vs Skipped

| Content | Treatment |
|---|---|
| Markdown cells | ✅ Kept as-is |
| Code cells | ✅ Fenced code blocks, labeled by index |
| `print()` / stdout | ✅ Kept, truncated if long |
| Error tracebacks | ✅ Kept, ANSI codes stripped |
| `text/plain` repr (DataFrames, etc.) | ✅ Kept |
| Raw cells (RST, config) | ✅ Kept with format label |
| Base64 images / plots | ❌ One-line placeholder |
| HTML blobs (widgets, rich tables) | ❌ One-line placeholder |
| Jupyter widgets | ❌ One-line placeholder |
| Empty cells | ❌ Silently dropped |
| Cell metadata, execution counts | ❌ Silently dropped |

Long outputs are truncated head+tail rather than hard-cut — you keep both
the start and end of a large DataFrame or log, with a notice in the middle.

---

## Before / After

**Before** — raw `.ipynb` JSON pasted into a chat window:

```json
{
 "cells": [
  {
   "cell_type": "code",
   "execution_count": 3,
   "metadata": {"collapsed": false, "jupyter": {"outputs_hidden": false}},
   "outputs": [
    {
     "data": {
      "text/html": ["<div>\n<style scoped>\n    .dataframe tbody tr th:only-of-type ..."],
      "text/plain": ["   col1  col2\n0     1     a\n1     2     b"]
     },
     "execution_count": 3,
     "metadata": {},
     "output_type": "execute_result"
    }
   ],
   "source": ["df.head()"]
  }
 ]
}
```

**After** — what `nb2md` produces:

````markdown
**Cell 3:**
```python
df.head()
```

**Output:**
```
   col1  col2
0     1     a
1     2     b
```
````

See [`examples/example_output.md`](examples/example_output.md) for a full
conversion of a real data analysis notebook.

---

## Python API

```python
from nb2md import convert
import json
from pathlib import Path

notebook = json.loads(Path("notebook.ipynb").read_text())
md, warnings = convert(notebook, nb_path=Path("notebook.ipynb"))

# md is a plain string — paste it, write it, POST it, whatever
print(md)
```

Full signature:

```python
def convert(
    notebook: dict,
    *,
    no_output: bool = False,       # omit cell outputs
    max_lines: int = 50,           # truncation threshold per output block
    lang: str | None = None,       # override auto-detected language tag
    nb_path: Path | None = None,   # used for title extraction
    include_raw: bool = True,      # include raw cells
) -> tuple[str, list[str]]:        # (markdown, warnings)
```

---

## Development

```bash
git clone https://github.com/abdallah-bodzz/nb2md
cd nb2md
pip install -e ".[dev]"
pytest
```

To add integration tests against real notebooks, drop `.ipynb` files into
`tests/fixtures/` — the fixture test picks them up automatically.

---

## Why Not `nbconvert`?

`nbconvert` is the right tool for HTML, PDF, and slides. It's not built for this:

- Pulls in Jinja2, pygments, nbformat, traitlets, and more (~6 MB of deps)
- Markdown output still embeds images as external `.png` files in a sidecar folder
- No concept of "strip everything an LLM can't read"

`nb2md` does one thing: make notebooks small enough and clean enough to paste
into a chat window. No dependencies. No config. No setup.

---

## Contributing

Bug reports and pull requests are welcome.
For substantial changes, open an issue first to discuss what you'd like to change.

---

## Author

**Abdallah A. Khames** · Lead Developer
[GitHub @abdallah-bodzz](https://github.com/abdallah-bodzz)

Built and maintained under **[BODZZ](https://github.com/BODZZ)**.

---

## License

MIT © 2025 [Abdallah A. Khames](https://github.com/abdallah-bodzz) / BODZZ