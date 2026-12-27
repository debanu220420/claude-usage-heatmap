"""Tests for claude_usage_heatmap.

Run: pytest -q
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date, timedelta

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from claude_usage_heatmap import core, heatmap, statusline  # noqa: E402


# --------------------------------------------------------------------------
# core: parsing
# --------------------------------------------------------------------------

def test_day_of_parses_iso_and_handles_garbage():
    assert core.day_of("2026-12-08T14:12:09.367Z") is not None
    assert core.day_of("2026-12-08T14:12:09") is not None
    assert core.day_of("") is None
    assert core.day_of("not-a-date") is None
    assert core.day_of(None) is None


def test_usage_of_extracts_totals_and_cost():
    rec = {
        "timestamp": "2026-12-08T14:12:09.367Z",
        "sessionId": "abc",
        "message": {
            "model": "claude-opus-4-6",
            "usage": {
                "input_tokens": 1000,
                "output_tokens": 500,
                "cache_creation_input_tokens": 2000,
                "cache_read_input_tokens": 4000,
            },
        },
    }
    d, row = core.usage_of(rec)
    assert row["tokens"] == 7500
    assert row["output"] == 500
    assert row["messages"] == 1
    assert row["session"] == "abc"
    # opus: 15 in, 75 out, 18.75 cache-write, 1.5 cache-read per Mtok
    expected = (1000 * 15 + 500 * 75 + 2000 * 18.75 + 4000 * 1.5) / 1_000_000
    assert row["cost"] == pytest.approx(expected)


@pytest.mark.parametrize(
    "rec",
    [
        {},
        {"message": None},
        {"message": {}},
        {"message": {"usage": None}},
        {"message": {"usage": {"input_tokens": 0, "output_tokens": 0}}},
        {"timestamp": "bogus", "message": {"usage": {"input_tokens": 5}}},
    ],
)
def test_usage_of_rejects_rows_without_usage(rec):
    assert core.usage_of(rec) is None


def test_price_for_matches_known_models_and_falls_back():
    assert core.price_for("claude-opus-4-6") == core.PRICING["opus"]
    assert core.price_for("Claude Sonnet 4.6") == core.PRICING["sonnet"]
    assert core.price_for("claude-haiku-4") == core.PRICING["haiku"]
    assert core.price_for("some-unknown-model") == core.DEFAULT_PRICE
    assert core.price_for("") == core.DEFAULT_PRICE


def test_collect_reads_transcripts_from_custom_dir(tmp_path, monkeypatch):
    proj = tmp_path / "projects" / "proj-a"
    proj.mkdir(parents=True)
    today = date.today().isoformat()
    rows = [
        {
            "timestamp": f"{today}T10:00:00.000Z",
            "sessionId": "s1",
            "message": {"model": "claude-sonnet-4", "usage": {"input_tokens": 100, "output_tokens": 20}},
        },
        {
            "timestamp": f"{today}T11:00:00.000Z",
            "sessionId": "s1",
            "message": {"model": "claude-sonnet-4", "usage": {"input_tokens": 50, "output_tokens": 10}},
        },
        {"type": "mode", "mode": "normal"},  # unrelated record
        {"timestamp": "not-a-date", "message": {"usage": {"input_tokens": 1}}},  # unparseable
    ]
    with open(proj / "session.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
        fh.write("{broken json\n")

    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    daily, start = core.collect(weeks=4)

    key = date.today()
    assert key in daily
    assert daily[key]["tokens"] == 180
    assert daily[key]["output"] == 30
    assert daily[key]["messages"] == 2
    assert daily[key]["sessions"] == {"s1"}
    assert start <= key


def test_collect_tolerates_missing_project_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "does-not-exist"))
    daily, start = core.collect(weeks=4)
    assert daily == {}
    assert isinstance(start, date)


# --------------------------------------------------------------------------
# core: shading
# --------------------------------------------------------------------------

def test_levels_are_empty_for_no_activity():
    assert core.levels([0, 0, 0]) == []
    assert core.levels([]) == []


def test_level_of_maps_monotonically():
    thresholds = core.levels([1, 2, 3, 4, 5, 6, 7, 8], n_levels=4)
    assert core.level_of(0, thresholds) == 0
    assert core.level_of(1, thresholds) >= 1
    assert core.level_of(8, thresholds) == 4
    seen = [core.level_of(v, thresholds) for v in range(0, 9)]
    assert seen == sorted(seen), "levels must not go down as the value grows"
    assert max(seen) <= 4


def test_fmt_helpers():
    assert core.fmt_num(999) == "999"
    assert core.fmt_num(1500) == "2k"
    assert core.fmt_num(2_400_000) == "2.4M"
    assert core.fmt_value(1.234, "cost") == "$1.23"
    assert core.fmt_value(1500, "tokens") == "2k"


# --------------------------------------------------------------------------
# heatmap: renderers
# --------------------------------------------------------------------------

def _fixture_daily():
    today = date.today()
    return {
        today - timedelta(days=1): {"tokens": 5000, "messages": 3, "cost": 0.5, "output": 100},
        today - timedelta(days=8): {"tokens": 100, "messages": 1, "cost": 0.01, "output": 5},
    }


def test_render_terminal_produces_a_grid():
    daily = _fixture_daily()
    start = date.today() - timedelta(weeks=7)
    text, by_date, thresholds = heatmap.render_terminal(daily, start, 8, "tokens", use_color=False)
    lines = text.splitlines()
    assert len(lines) >= 8  # month row + 7 weekday rows + legend
    assert "Less" in text and "More" in text and "tokens" in text
    assert by_date  # dates were returned
    assert isinstance(thresholds, list)


def test_render_terminal_emits_ansi_when_asked():
    start = date.today() - timedelta(weeks=3)
    plain, _, _ = heatmap.render_terminal(_fixture_daily(), start, 4, "tokens", use_color=False)
    colored, _, _ = heatmap.render_terminal(_fixture_daily(), start, 4, "tokens", use_color=True)
    assert "\x1b[" not in plain
    assert "\x1b[" in colored


def test_render_html_is_self_contained_and_complete():
    start = date.today() - timedelta(weeks=52)
    html = heatmap.render_html(_fixture_daily(), start, 52, "tokens")
    assert html.lstrip().lower().startswith("<!doctype html>")
    assert html.count("<body>") == 1
    assert html.rstrip().endswith("</html>")
    assert "data-tip" in html and "addEventListener" in html
    # every placeholder was substituted
    assert not re.search(r"__[A-Z]+__", html)
    # 53 weeks * 7 days worth of cells
    assert 350 <= html.count('class="cell"') <= 380
    # no external resources
    assert "http://" not in html and "https://" not in html
    for level in ("1", "2", "3", "4"):
        assert f'data-l="{level}"' in html


@pytest.mark.parametrize("metric", ["tokens", "output", "messages", "cost"])
def test_html_renders_every_metric(metric):
    daily = {date.today(): {"tokens": 10, "messages": 1, "cost": 0.02, "output": 4}}
    html = heatmap.render_html(daily, date.today() - timedelta(weeks=2), 3, metric)
    assert core.UNIT[metric] in html


# --------------------------------------------------------------------------
# heatmap: CLI
# --------------------------------------------------------------------------

def test_cli_plain_run_writes_grid(capsys):
    assert heatmap.main(["--weeks", "4", "--plain"]) == 0
    out = capsys.readouterr().out
    assert "Less" in out and "More" in out


def test_cli_rejects_bad_args():
    with pytest.raises(SystemExit) as exc:
        heatmap.main(["--metric", "nope"])
    assert exc.value.code == 2
    with pytest.raises(SystemExit) as exc:
        heatmap.main(["--weeks", "abc"])
    assert exc.value.code == 2


def test_cli_writes_html_and_creates_dirs(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "cfg"))
    target = tmp_path / "deep" / "nested" / "usage.html"
    assert heatmap.main(["--weeks", "6", "--html", str(target)]) == 0
    assert target.exists()
    assert "wrote" in capsys.readouterr().out
    assert target.read_text(encoding="utf-8").lstrip().startswith("<!doctype")


def test_cli_version_flag(capsys):
    assert heatmap.main(["--version"]) == 0
    assert "claude-usage-heatmap" in capsys.readouterr().out


# --------------------------------------------------------------------------
# statusline
# --------------------------------------------------------------------------

def test_statusline_fmt():
    assert statusline.fmt(0) == "0"
    assert statusline.fmt(999) == "999"
    assert statusline.fmt(1500) == "2k"
    assert statusline.fmt(2_500_000) == "2.5M"


def test_statusline_renders_one_line_with_model():
    today = date.today()
    days = {today.isoformat(): 1_200_000, (today - timedelta(days=1)).isoformat(): 300_000}
    line = statusline.render({"model": {"display_name": "Opus"}}, days)
    assert "\n" not in line
    assert "Opus" in line
    assert "tok today" in line
    assert "\x1b[" in line  # has colour


def test_statusline_handles_missing_or_odd_model():
    days = {date.today().isoformat(): 10}
    assert "tok today" in statusline.render({}, days)
    assert "tok today" in statusline.render({"model": None}, days)
    assert "tok today" in statusline.render({"model": "a-string"}, days)


def test_statusline_render_with_no_data():
    line = statusline.render({}, {})
    assert "tok today" in line
    assert "0" in line


def test_statusline_load_days_roundtrip(tmp_path, monkeypatch):
    proj = tmp_path / "projects" / "p"
    proj.mkdir(parents=True)
    stamp = date.today().isoformat()
    with open(proj / "s.jsonl", "w", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "timestamp": f"{stamp}T09:00:00.000Z",
                    "message": {"model": "claude-sonnet-4", "usage": {"input_tokens": 40, "output_tokens": 2}},
                }
            )
            + "\n"
        )
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    days = statusline.load_days()
    assert days.get(stamp) == 42
    # cache file was written and reused
    cache = tmp_path / "state" / "usage-statusline.json"
    assert cache.exists()
    assert statusline.load_days() == days


def test_statusline_main_never_raises(monkeypatch, capsys):
    class Boom:
        def isatty(self):
            return False

        def read(self, *a, **k):
            raise RuntimeError("no stdin")

    monkeypatch.setattr(sys, "stdin", Boom())
    assert statusline.main() == 0
