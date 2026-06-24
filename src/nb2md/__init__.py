"""
nb2md — Convert Jupyter notebooks to lean Markdown for AI chat consumption.

Quick start:
    >>> from nb2md import convert
    >>> import json
    >>> from pathlib import Path
    >>> md, warnings = convert(json.loads(Path("notebook.ipynb").read_text()))
"""

from .core import DEFAULT_MAX_OUTPUT_LINES, convert, detect_language

__version__ = "1.0.0"
__all__ = ["convert", "detect_language", "DEFAULT_MAX_OUTPUT_LINES"]
