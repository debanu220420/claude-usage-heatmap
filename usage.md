---
description: Claude Code usage heatmap (GitHub-style) for the last N weeks
allowed-tools: Bash(claude-usage-heatmap *)
disable-model-invocation: true
argument-hint: "[weeks] [--metric tokens|output|messages|cost] [--html path]"
---

Run the usage heatmap and show its output verbatim in a fenced code block.

```
claude-usage-heatmap $ARGUMENTS
```

Rules:
- If `$ARGUMENTS` is empty, pass nothing (defaults to 52 weeks, tokens).
- Translate plain requests into flags: a number becomes `--weeks N`; "cost", "messages", or "output" become `--metric <name>`.
- The long-lived shell is not a TTY, so ANSI colour is stripped. Wrap the result in a ```text fence and do not reformat the grid.
- For the interactive browser version, append `--html` with an absolute path outside the repo, then report the path.
- If the command fails, report the error and the exact command that ran.
