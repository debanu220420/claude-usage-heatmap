# claude-usage-heatmap

GitHub-style contribution grid for your **Claude Code** usage, rendered straight from the
transcripts already on your disk. No account, no API key, no network calls.

```
      Jan        Feb        Mar        Apr        May        Jun
    ░░▓▓▓░░▓▓▓▓▓░░▓▓▓▓▓▓░░░▓▓▓▓▓▓▓▓░░▓▓▓▓▓▓▓▓▓░░▓▓▓▓░░░░▓▓▓▓▓▓▓
Mon ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
    ▓▓▓▓▓▓▓▓▓▓▓▓░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░▓▓▓▓▓▓▓
Wed ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
    ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░
Fri ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
    ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░

   Less ░░ ▒▒ ▓▓ ██ More      182M tokens in the last 52 weeks
```

Two front ends ship in one package:

| Command | What it does |
| --- | --- |
| `claude-usage-heatmap` | 52-week grid in your terminal, or a standalone interactive HTML page |
| `claude-usage-statusline` | One-line Claude Code status line: today's tokens, 7-day total, streak, 21-day sparkline |

## Install

Requires Python 3.9+. No runtime dependencies.

```bash
pip install .
```

Per-user install if your system Python is managed:

```bash
pip install --user .
```

For development (adds `pytest`):

```bash
pip install -e ".[dev]"
```

## Usage

```bash
claude-usage-heatmap                      # last 52 weeks by tokens
claude-usage-heatmap --weeks 26           # narrower window
claude-usage-heatmap --metric output      # shade by output tokens
claude-usage-heatmap --metric cost        # shade by estimated USD
claude-usage-heatmap --metric messages    # shade by assistant messages
claude-usage-heatmap --plain              # no ANSI colour
claude-usage-heatmap --html usage.html    # interactive page, opens in any browser
claude-usage-heatmap --version
```

### Metrics

| `--metric` | Meaning |
| --- | --- |
| `tokens` *(default)* | input + output + cache write + cache read |
| `output` | output tokens only |
| `messages` | assistant messages carrying usage |
| `cost` | estimated USD from the built-in price table |

Cost is an **estimate**. Prices live in `PRICING` in
[`core.py`](src/claude_usage_heatmap/core.py) and are applied per model family
(`opus`, `sonnet`, `haiku`, otherwise sonnet rates). Subscription plans are not billed
per token, so treat the number as a relative volume indicator, not an invoice.

### HTML output

`--html PATH` writes one self-contained file: no CDN, no JavaScript build step, no
external fonts. Each cell carries a hover tooltip with the date, value, and message
count, and the palette follows `prefers-color-scheme`. The page also reports total,
active days, longest streak, and best day. Transcript count and sync time are printed in
the footer.

## Status line

Wire it into `~/.claude/settings.json`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "claude-usage-statusline"
  }
}
```

Output looks like:

```
2.1Mtok today │ 7d 11M │ ● 12d │ ▁▂▄▅▆▇█▇▅▄▃▂▁▂▃▄▆▇█▇▆ │ Opus 5.5
```

The status line is defensive by design: any exception is swallowed and an empty line is
printed, so it can never break your prompt. Scans are cached in
`<claude-config>/state/usage-statusline.json` with a 120-second TTL that is invalidated as
soon as a transcript is newer than the cache.

## Where the data comes from

Claude Code appends one JSONL record per turn under
`~/.claude/projects/**/*.jsonl` (or `$CLAUDE_CONFIG_DIR/projects/**/*.jsonl`). Each
record that carries `message.usage` contributes token counts and a model string. This
package reads those files read-only, aggregates by **local** date, and writes nothing
back except the status-line cache.

Nothing leaves your machine. There is no telemetry, no network client, and no
dependency outside the standard library.

Set `CLAUDE_CONFIG_DIR` to point at a different profile:

```bash
CLAUDE_CONFIG_DIR=/mnt/backup/.claude claude-usage-heatmap
```

## Library use

```python
from claude_usage_heatmap import collect, render_html, render_terminal

daily, start = collect(weeks=26)          # {date: {...stats...}}, window start
text, by_date, thresholds = render_terminal(daily, start, 26, "tokens")
open("usage.html", "w", encoding="utf-8").write(render_html(daily, start, 26, "cost"))
```

## Layout

```
src/claude_usage_heatmap/
  core.py        transcript parsing, pricing, aggregation, level thresholds
  heatmap.py     terminal grid, HTML renderer, `claude-usage-heatmap` entry point
  statusline.py  status-line renderer and cache, `claude-usage-statusline` entry point
tests/           pytest suite (synthetic transcripts, no real data needed)
scripts/         helper scripts for local development
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

Tests build a throwaway `CLAUDE_CONFIG_DIR` with synthetic transcripts, so they never
read your real usage data. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[MIT](LICENSE)
