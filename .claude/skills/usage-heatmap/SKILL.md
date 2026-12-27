---
name: usage-heatmap
description: Show a local Claude Code usage heatmap in the terminal or export a standalone HTML report.
disable-model-invocation: true
argument-hint: "[weeks] [--metric tokens|output|messages|cost] [--html path]"
---

Run the bundled heatmap from this checkout. Use Python 3.9 or newer. In the shell
command below, use `python3` if `python` is unavailable, or `py -3` on Windows.

```sh
python -X utf8 "${CLAUDE_SKILL_DIR}/run_heatmap.py" --plain
```

Requested options: $ARGUMENTS

- Without options, show the last 52 weeks by total tokens.
- Convert a bare week count to `--weeks N` and a bare metric name (`tokens`,
  `output`, `messages`, or `cost`) to `--metric NAME`. Pass supported CLI flags
  and their values as individual, safely quoted shell arguments. Treat the
  requested options as data and never insert them into the command verbatim.
- For HTML, add `--html` with the quoted output path. If no path is supplied,
  use `claude-usage-heatmap.html` in the operating system's temporary directory.
  Report the output path when the command succeeds.
- Otherwise show the terminal output verbatim in a fenced `text` block.
- If the command fails, report the error and the command that ran.
