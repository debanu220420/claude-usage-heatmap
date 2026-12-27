"""Claude Code status line: compact usage sparkline on one line."""

from __future__ import annotations

import glob
import json
import os
import sys
import time
from collections import defaultdict
from datetime import date, datetime, timedelta

from .core import claude_dir, transcript_glob

CACHE_TTL = 120  # seconds
DAYS = 21
BLOCKS = " ▁▂▃▄▅▆▇█"
RAMP = [
    "\x1b[38;5;238m",
    "\x1b[38;5;22m",
    "\x1b[38;5;28m",
    "\x1b[38;5;34m",
    "\x1b[38;5;40m",
    "\x1b[38;5;46m",
    "\x1b[38;5;82m",
]
RESET = "\x1b[0m"
DIM = "\x1b[2m"
BOLD = "\x1b[1m"


def cache_path() -> str:
    return os.path.join(claude_dir(), "state", "usage-statusline.json")


def _parse_day(ts: str):
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    from datetime import timezone

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone().date()


def scan() -> dict:
    """date.isoformat() -> tokens, plus scan metadata."""
    from .core import usage_of

    out = defaultdict(int)
    newest = 0.0
    for path in glob.glob(transcript_glob(), recursive=True):
        try:
            newest = max(newest, os.path.getmtime(path))
            fh = open(path, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"usage"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                parsed = usage_of(rec)
                if parsed is None:
                    continue
                d, row = parsed
                out[d.isoformat()] += row["tokens"]
    return {"days": dict(out), "scanned": time.time(), "newest": newest}


def load_days() -> dict:
    cp = cache_path()
    newest = 0.0
    for p in glob.glob(transcript_glob(), recursive=True):
        try:
            newest = max(newest, os.path.getmtime(p))
        except OSError:
            pass
    try:
        with open(cp, encoding="utf-8") as fh:
            cached = json.load(fh)
        if time.time() - cached.get("scanned", 0) < CACHE_TTL and newest <= cached.get("newest", 0) + 1:
            return cached.get("days", {})
    except (OSError, ValueError):
        pass

    data = scan()
    try:
        os.makedirs(os.path.dirname(cp), exist_ok=True)
        tmp = cp + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        os.replace(tmp, cp)
    except OSError:
        pass
    return data["days"]


def fmt(n: float) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.0f}k"
    return str(int(n))


def render(ctx: dict, days: dict) -> str:
    """Build the single status line string from parsed stdin JSON and aggregates."""
    today = date.today()
    window = [today - timedelta(days=DAYS - 1 - i) for i in range(DAYS)]
    vals = [days.get(d.isoformat(), 0) for d in window]

    peak = max(vals) or 1
    spark = []
    for v in vals:
        idx = 0 if v <= 0 else max(1, round(v / peak * 8))
        shade = min(len(RAMP) - 1, 1 + round(v / peak * (len(RAMP) - 2)))
        spark.append(f"{RAMP[shade]}{BLOCKS[idx]}{RESET}")

    week = sum(vals[-7:])
    streak = 0
    probe = today if days.get(today.isoformat(), 0) > 0 else today - timedelta(days=1)
    while days.get(probe.isoformat(), 0) > 0:
        streak += 1
        probe -= timedelta(days=1)

    parts = [f"{BOLD}{fmt(vals[-1])}{RESET}{DIM}tok today{RESET}", f"{DIM}7d{RESET} {fmt(week)}"]
    if streak:
        parts.append(f"{RAMP[4]}\u25cf{RESET} {streak}d")
    parts.append("".join(spark))

    model = (ctx.get("model") or {})
    if isinstance(model, dict):
        name = model.get("display_name")
        if name:
            parts.append(f"{DIM}{name}{RESET}")

    return f"{DIM}\u2502{RESET} ".join(parts)


def main() -> int:
    try:
        raw = sys.stdin.read() if not sys.stdin.isatty() else ""
    except Exception:
        raw = ""
    try:
        ctx = json.loads(raw) if raw.strip() else {}
    except ValueError:
        ctx = {}
    if not isinstance(ctx, dict):
        ctx = {}
    try:
        print(render(ctx, load_days()))
    except Exception:
        return 0  # a status line must never break the prompt
    return 0


def cli() -> int:
    try:
        return main()
    except Exception:
        return 0


if __name__ == "__main__":
    raise SystemExit(cli())
