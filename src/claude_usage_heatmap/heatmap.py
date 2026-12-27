"""52-week GitHub-style heatmap: terminal grid and standalone HTML."""

from __future__ import annotations

import argparse
import glob
import os
import sys
from datetime import date, datetime, timedelta

from .core import (
    UNIT,
    collect,
    fmt_num,
    fmt_value,
    level_of,
    levels,
    transcript_glob,
    value_of,
)

BLOCKS = " ░▒▓█"
# GitHub-like green ramp, 256-colour xterm codes
RAMP = [
    "\x1b[38;5;22m",
    "\x1b[38;5;28m",
    "\x1b[38;5;34m",
    "\x1b[38;5;40m",
    "\x1b[38;5;46m",
]
RESET = "\x1b[0m"


def render_terminal(daily, start, weeks, metric, use_color=False):
    """Render the grid as text. Returns (text, by_date, thresholds)."""
    today = date.today()
    dates = [start + timedelta(days=i) for i in range((today - start).days + 1)]
    values = [value_of(daily.get(d, {}), metric) for d in dates]
    thresholds = levels(values)
    by_date = dict(zip(dates, values))

    # Column = week, row = weekday; align the first column to Sunday
    grid_start = start - timedelta(days=(start.weekday() + 1) % 7)
    cols = ((today - grid_start).days // 7) + 1

    month_row = [" "] * (cols * 2)
    for w in range(cols):
        first = grid_start + timedelta(weeks=w)
        for off in range(7):
            d = first + timedelta(days=off)
            if d.day <= 7 and d <= today:
                for i, ch in enumerate(d.strftime("%b")):
                    pos = w * 2 + i
                    if pos < len(month_row):
                        month_row[pos] = ch
                break

    lines = ["".join(month_row).rstrip()]
    day_names = ["", "Mon", "", "Wed", "", "Fri", ""]
    total = 0.0

    for row in range(7):
        cells = []
        for w in range(cols):
            d = grid_start + timedelta(weeks=w, days=row)
            if d < start or d > today:
                cells.append("  ")
                continue
            v = by_date.get(d, 0)
            total += v
            lvl = level_of(v, thresholds)
            cells.append(f"{RAMP[lvl]}██{RESET}" if use_color else BLOCKS[lvl] * 2)
        lines.append(f"{day_names[row].ljust(3)}{''.join(cells).rstrip()}")

    legend = "   "
    for lvl in range(5):
        legend += f"{RAMP[lvl]}██{RESET} " if use_color else BLOCKS[lvl] * 2 + " "
    lines.append("")
    lines.append(
        f"   Less {legend} More      {fmt_value(total, metric)} {UNIT[metric]} "
        f"in the last {weeks} weeks"
    )
    return "\n".join(lines), by_date, thresholds


HTML_TMPL = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Claude Code usage</title>
<style>
  :root{
    --bg:#0d1117; --card:#161b22; --border:#30363d; --fg:#e6edf3; --muted:#8b949e;
    --l0:#161b22; --l1:#0e4429; --l2:#006d32; --l3:#26a641; --l4:#39d353;
  }
  @media (prefers-color-scheme: light){
    :root{--bg:#fff;--card:#f6f8fa;--border:#d0d7de;--fg:#1f2328;--muted:#656d76;
      --l0:#ebedf0;--l1:#9be9a8;--l2:#40c463;--l3:#30a14e;--l4:#216e39;}
  }
  *{box-sizing:border-box}
  body{margin:0;padding:24px;background:var(--bg);color:var(--fg);
    font:14px/1.5 ui-sans-serif,-apple-system,"Segoe UI",sans-serif}
  h1{font-size:16px;font-weight:600;margin:0 0 4px}
  .sub{color:var(--muted);font-size:12px;margin-bottom:16px}
  .panel{background:var(--card);border:1px solid var(--border);border-radius:6px;padding:16px;
    overflow-x:auto}
  .months,.grid{display:grid;grid-auto-flow:column;gap:3px}
  .months{margin-left:30px;color:var(--muted);font-size:11px;margin-bottom:4px}
  .wrap{display:flex;gap:6px}
  .days{display:grid;grid-template-rows:repeat(7,11px);gap:3px;color:var(--muted);
    font-size:9px;align-items:center;width:24px;text-align:right}
  .grid{grid-template-rows:repeat(7,11px)}
  .cell{width:11px;height:11px;border-radius:2px;background:var(--l0);
    outline:1px solid rgba(240,246,252,.06);outline-offset:-1px;cursor:pointer}
  .cell[data-l="1"]{background:var(--l1)} .cell[data-l="2"]{background:var(--l2)}
  .cell[data-l="3"]{background:var(--l3)} .cell[data-l="4"]{background:var(--l4)}
  .cell:hover{outline:1px solid var(--fg)}
  .foot{display:flex;justify-content:space-between;align-items:center;margin-top:14px;
    color:var(--muted);font-size:12px;flex-wrap:wrap;gap:8px}
  .legend{display:flex;align-items:center;gap:3px}
  .legend .cell{cursor:default}
  .stats{display:flex;gap:24px;flex-wrap:wrap;margin-top:16px}
  .stat b{display:block;font-size:20px;font-weight:600;color:var(--fg)}
  .stat span{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.04em}
  #tip{position:fixed;pointer-events:none;background:#010409;color:#e6edf3;
    border:1px solid var(--border);padding:4px 8px;border-radius:4px;font-size:12px;
    opacity:0;transition:opacity .1s;white-space:nowrap;z-index:9}
</style></head><body>
<h1>__TOTAL__ __UNIT__ the last __WEEKS__ weeks</h1>
<div class="sub">__ACTIVE__ active days &middot; best day __BEST__ &middot; Claude Code usage</div>
<div class="panel">
  <div class="months">__MONTHS__</div>
  <div class="wrap"><div class="days">__DAYS__</div><div class="grid">__CELLS__</div></div>
  <div class="foot">
    <div class="legend">Less <span class="cell"></span><span class="cell" data-l="1"></span>
      <span class="cell" data-l="2"></span><span class="cell" data-l="3"></span>
      <span class="cell" data-l="4"></span> More</div>
    <div>__FOOTNOTE__</div>
  </div>
</div>
<div class="stats">__STATS__</div>
<div id="tip"></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('.cell[data-tip]').forEach(c=>{
  c.addEventListener('mousemove',e=>{tip.textContent=c.dataset.tip;tip.style.opacity=1;
    tip.style.left=(e.clientX+12)+'px';tip.style.top=(e.clientY-28)+'px';});
  c.addEventListener('mouseleave',()=>tip.style.opacity=0);
});
</script>
</body></html>"""


def render_html(daily, start, weeks, metric):
    """Render a self-contained interactive HTML page as a string."""
    today = date.today()
    grid_start = start - timedelta(days=(start.weekday() + 1) % 7)
    cols = ((today - grid_start).days // 7) + 1
    in_window = [
        grid_start + timedelta(weeks=w, days=r) for w in range(cols) for r in range(7)
    ]
    thresholds = levels(
        [value_of(daily.get(d, {}), metric) for d in in_window if start <= d <= today]
    )

    cells = []
    for w in range(cols):
        for r in range(7):
            d = grid_start + timedelta(weeks=w, days=r)
            if d < start or d > today:
                cells.append('<span class="cell" style="visibility:hidden"></span>')
                continue
            st = daily.get(d, {})
            v = value_of(st, metric)
            lvl = level_of(v, thresholds)
            stamp = d.strftime("%a, %b %d %Y")
            if v > 0:
                tip = f"{fmt_value(v, metric)} {UNIT[metric]} \u00b7 {stamp}"
                if st.get("messages"):
                    tip += f" \u00b7 {st['messages']} msgs"
            else:
                tip = f"No usage \u00b7 {stamp}"
            cells.append(f'<span class="cell" data-l="{lvl}" data-tip="{tip}"></span>')

    months, seen = [], set()
    for w in range(cols):
        first = grid_start + timedelta(weeks=w)
        for off in range(7):
            d = first + timedelta(days=off)
            if d.day <= 7 and d <= today and d.month not in seen:
                seen.add(d.month)
                months.append(d.strftime("%b"))
                break
        else:
            months.append("")
    month_cells = "".join(
        f'<span style="width:11px;grid-row:1">{m}</span>' for m in months
    )
    days = "".join(f"<span>{n}</span>" for n in ["", "Mon", "", "Wed", "", "Fri", ""])

    window = [d for d in in_window if start <= d <= today]
    total = sum(value_of(daily.get(d, {}), metric) for d in window)
    active = sum(1 for d in window if value_of(daily.get(d, {}), metric) > 0)
    best = max((value_of(daily.get(d, {}), metric) for d in window), default=0)
    streak = cur = 0
    for d in window:
        if value_of(daily.get(d, {}), metric) > 0:
            cur += 1
            streak = max(streak, cur)
        else:
            cur = 0

    stats = [
        (fmt_num(total) if metric != "cost" else f"${total:.2f}", "total"),
        (str(active), "active days"),
        (f"{streak}d", "longest streak"),
        (fmt_value(best, metric), "best day"),
    ]
    stats_html = "".join(
        f"<div class='stat'><b>{a}</b><span>{b}</span></div>" for a, b in stats
    )

    n_files = len(glob.glob(transcript_glob(), recursive=True))
    note = f"{n_files} transcripts &middot; last synced {datetime.now().strftime('%H:%M')}"

    return (
        HTML_TMPL.replace("__MONTHS__", month_cells)
        .replace("__DAYS__", days)
        .replace("__CELLS__", "".join(cells))
        .replace("__STATS__", stats_html)
        .replace("__TOTAL__", fmt_value(total, metric))
        .replace("__UNIT__", UNIT[metric])
        .replace("__WEEKS__", str(weeks))
        .replace("__ACTIVE__", str(active))
        .replace("__BEST__", fmt_value(best, metric))
        .replace("__FOOTNOTE__", note)
    )


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="claude-usage-heatmap",
        description="GitHub-style usage heatmap for Claude Code transcripts.",
    )
    ap.add_argument("--weeks", type=int, default=52, help="window size in weeks (default 52)")
    ap.add_argument(
        "--metric",
        choices=sorted(UNIT),
        default="tokens",
        help="what to shade by (default tokens)",
    )
    ap.add_argument("--html", metavar="PATH", help="write standalone HTML instead of a grid")
    ap.add_argument("--no-color", action="store_true", help="disable ANSI colour")
    ap.add_argument("--plain", action="store_true", help="ASCII blocks only, no ANSI")
    ap.add_argument("--version", action="store_true", help="print version and exit")
    args = ap.parse_args(argv)

    if args.version:
        from . import __version__

        print(f"claude-usage-heatmap {__version__}")
        return 0

    daily, start = collect(args.weeks)

    if args.html:
        html = render_html(daily, start, max(args.weeks, 1), args.metric)
        out = os.path.abspath(os.path.expanduser(args.html))
        parent = os.path.dirname(out)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(html)
        print(f"wrote {out} ({len(html)} bytes)")
        return 0

    use_color = sys.stdout.isatty() and not (args.no_color or args.plain)
    text, _, _ = render_terminal(daily, start, args.weeks, args.metric, use_color)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
