"""Shared data layer: parse Claude Code transcripts, aggregate per day."""

from __future__ import annotations

import glob
import json
import os
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

# USD per million tokens: (input, output, cache-write, cache-read)
PRICING = {
    "opus": (15.0, 75.0, 18.75, 1.5),
    "sonnet": (3.0, 15.0, 3.75, 0.3),
    "haiku": (0.8, 4.0, 1.0, 0.08),
}
DEFAULT_PRICE = PRICING["sonnet"]

UNIT = {
    "tokens": "tokens",
    "output": "output tokens",
    "messages": "messages",
    "cost": "USD",
}


def claude_dir() -> str:
    """Root of the Claude Code config, honouring CLAUDE_CONFIG_DIR."""
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(
        os.path.expanduser("~"), ".claude"
    )


def transcript_glob() -> str:
    return os.path.join(claude_dir(), "projects", "**", "*.jsonl")


def price_for(model: str):
    m = (model or "").lower()
    for key, p in PRICING.items():
        if key in m:
            return p
    return DEFAULT_PRICE


def day_of(ts: str):
    """ISO timestamp -> local date. Invalid input -> None."""
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone().date()


def usage_of(rec):
    """(day, stats-dict) from one transcript record, or None if it has no usage."""
    msg = rec.get("message")
    if not isinstance(msg, dict):
        return None
    usage = msg.get("usage")
    if not isinstance(usage, dict):
        return None
    d = day_of(rec.get("timestamp", ""))
    if d is None:
        return None

    inp = usage.get("input_tokens") or 0
    out = usage.get("output_tokens") or 0
    cw = usage.get("cache_creation_input_tokens") or 0
    cr = usage.get("cache_read_input_tokens") or 0
    total = inp + out + cw + cr
    if total == 0:
        return None  # synthetic / error rows carry zero usage

    pin, pout, pcw, pcr = price_for(msg.get("model", ""))
    return d, {
        "tokens": total,
        "output": out,
        "messages": 1,
        "cost": (inp * pin + out * pout + cw * pcw + cr * pcr) / 1_000_000,
        "session": rec.get("sessionId"),
    }


def collect(weeks: int = 52):
    """Aggregate transcripts per day.

    Returns (daily, start) where daily maps date -> stats dict and start is the
    Sunday-aligned first day of the requested window. Missing transcript dir
    yields an empty mapping rather than an error.
    """
    daily = defaultdict(
        lambda: {"tokens": 0, "messages": 0, "cost": 0.0, "output": 0, "sessions": set()}
    )
    for path in glob.glob(transcript_glob(), recursive=True):
        try:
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
                bucket = daily[d]
                bucket["tokens"] += row["tokens"]
                bucket["output"] += row["output"]
                bucket["messages"] += row["messages"]
                bucket["cost"] += row["cost"]
                if row["session"]:
                    bucket["sessions"].add(row["session"])

    today = date.today()
    start = today - timedelta(days=today.weekday()) - timedelta(weeks=max(weeks, 1) - 1)
    return {d: v for d, v in daily.items() if d >= start}, start


def value_of(stats, metric: str) -> float:
    return float(stats.get(metric, 0) or 0)


def levels(values, n_levels: int = 4):
    """Quantile cut points so a few heavy days don't wash out the grid."""
    nums = sorted(v for v in values if v > 0)
    if not nums:
        return []
    out = []
    for i in range(1, n_levels):
        idx = int(len(nums) * i / n_levels)
        out.append(nums[min(idx, len(nums) - 1)])
    return out


def level_of(v: float, thresholds) -> int:
    if v <= 0:
        return 0
    lvl = 1
    for t in thresholds:
        if v > t:
            lvl += 1
    return min(lvl, 4)


def fmt_num(n: float) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.0f}k"
    return str(int(n))


def fmt_value(v: float, metric: str) -> str:
    return f"${v:.2f}" if metric == "cost" else fmt_num(v)


CLAUDE_DIR = claude_dir()
