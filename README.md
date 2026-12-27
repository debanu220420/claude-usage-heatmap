# claude-usage-heatmap

<img src="docs/images/claude-usage-heatmap-logo.png" alt="Claude Usage Heatmap logo" width="88" height="88">

GitHub-style contribution grid for your **Claude Code** usage, rendered straight from the
transcripts already on your disk. The standalone CLI runs offline.

![A 52-week Claude Code token usage heatmap with activity levels and usage totals, generated from synthetic data](docs/images/heatmap-preview.png)

Two front ends ship in one package:

| Command | What it does |
| --- | --- |
| `claude-usage-heatmap` | 52-week grid in your terminal, or a standalone interactive HTML page |
| `claude-usage-statusline` | One-line Claude Code status line: today's tokens, 7-day total, streak, 21-day sparkline |

## Quick start

Requires Python 3.9+ and local Claude Code transcripts. Install from a clone of this repo.

```bash
git clone https://github.com/debanu220420/claude-usage-heatmap.git
cd claude-usage-heatmap
```

**Windows Command Prompt**

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install .
claude-usage-heatmap --weeks 4
```

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
claude-usage-heatmap --weeks 4
```

### Run it inside Claude Code

Copy `usage.md` from the clone into your personal Claude Code commands directory as
`usage-heatmap.md`. This gives it the name `/usage-heatmap` and avoids a collision with
Claude Code's built-in `/usage` command.

**Windows Command Prompt**

```bat
if not exist "%USERPROFILE%\.claude\commands" mkdir "%USERPROFILE%\.claude\commands"
copy usage.md "%USERPROFILE%\.claude\commands\usage-heatmap.md"
```

**macOS or Linux**

```bash
mkdir -p "$HOME/.claude/commands"
cp usage.md "$HOME/.claude/commands/usage-heatmap.md"
```

These examples use the default Claude Code config directory. If you set
`CLAUDE_CONFIG_DIR`, use its `commands` subdirectory.

Start a new Claude Code session from the same terminal so it can find
`claude-usage-heatmap` on `PATH`. At the Claude Code prompt, try:

| Command | Result |
| --- | --- |
| `/usage-heatmap` | Last 52 weeks of total tokens |
| `/usage-heatmap 8` | Last 8 weeks of total tokens |
| `/usage-heatmap 8 --metric cost` | Last 8 weeks of estimated cost |

If Claude Code prompts for permission, review the heatmap command and approve it to run.
If the slash command is missing, verify the filename and start a new session. If
`claude-usage-heatmap` is missing, activate the virtual environment again before starting
Claude Code.

## CLI reference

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
