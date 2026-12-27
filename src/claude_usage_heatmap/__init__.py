"""Claude Code usage heatmap: GitHub-contribution style usage grids.

Public API:
    collect(...)      -> daily usage aggregates from Claude Code transcripts
    render_heatmap()  -> 52-week terminal grid
    render_html()     -> standalone interactive HTML page
"""

from .core import (
    CLAUDE_DIR,
    collect,
    day_of,
    fmt_value,
    level_of,
    levels,
    price_for,
    value_of,
    UNIT,
)
from .heatmap import main as heatmap_main, render_html, render_terminal
from .statusline import main as statusline_main

__version__ = "1.0.0"

__all__ = [
    "CLAUDE_DIR",
    "collect",
    "day_of",
    "fmt_value",
    "level_of",
    "levels",
    "price_for",
    "value_of",
    "UNIT",
    "heatmap_main",
    "statusline_main",
    "render_html",
    "render_terminal",
    "__version__",
]
