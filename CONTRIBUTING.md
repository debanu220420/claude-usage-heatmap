# Contributing

Thanks for taking a look. This is a small, dependency-free package; the bar is
"does it stay dependency-free and does it keep the renderers honest".

## Setup

```bash
git clone https://github.com/debanu220420/claude-usage-heatmap.git
cd claude-usage-heatmap
python -m venv .venv
```

Activate it, then:

```bash
pip install -e ".[dev]"
pytest
```

On Windows PowerShell the activation line is `.venv\Scripts\Activate.ps1`.

## Ground rules

1. **Standard library only at runtime.** `dependencies = []` in `pyproject.toml` stays
   empty. Test tooling may grow (`pytest` today), but nothing ships to users.
2. **Read-only on user data.** Never write into `~/.claude/projects`. The status-line
   cache under `<claude-config>/state/` is the only file written, and it must stay
   failure-tolerant.
3. **No network.** No telemetry, no update checks, no remote fonts or CDNs in the HTML.
4. **Python 3.9+.** Do not use `match`, `X | Y` annotations at runtime without
   `from __future__ import annotations`, or `tomllib`.
5. **A status line must never raise.** `claude-usage-statusline` exits 0 and prints
   something printable even on malformed stdin or a corrupt cache.

## Tests

```bash
pytest                 # full suite
pytest -k heatmap      # one area
```

Tests must not read real transcripts. Set `CLAUDE_CONFIG_DIR` to a `tmp_path` fixture
and write synthetic JSONL there:

```python
rec = {
    "timestamp": "2026-01-15T10:00:00Z",
    "sessionId": "s1",
    "message": {
        "model": "claude-sonnet-5-6",
        "usage": {
            "input_tokens": 100,
            "output_tokens": 50,
            "cache_creation_input_tokens": 0,
            "cache_read_input_tokens": 0,
        },
    },
}
```

Note that `core.CLAUDE_DIR` is captured at import time; prefer passing paths through
`CLAUDE_CONFIG_DIR` and re-importing, or call `core.claude_dir()` rather than reading
the module constant.

## Style

- Follow the existing shape: module docstring, `from __future__ import annotations`,
  module-level constants in caps, small pure helpers above the CLI.
- Keep `main(argv=None) -> int` for the CLI entry points so tests can call them.
- No new runtime output on the happy path beyond the grid or the one status line.
- Formatting is not enforced by a tool; match surrounding code.

## Submitting

1. Fork, branch from `main` (`fix/streak-off-by-one`, `feat/week-start-monday`).
2. One focused change per pull request, with a test that fails before it.
3. Update `CHANGELOG.md` under `## [Unreleased]`.
4. Run `pytest` and paste the summary in the description.
5. CI must be green before review.

## Reporting bugs

Open an issue with:

- your OS and `python --version`
- `claude-usage-heatmap --version`
- the exact command and the output (redact paths if they identify you)
- whether `CLAUDE_CONFIG_DIR` is set

**Do not paste raw transcript lines.** They contain prompts, file paths, and source
code. A description of the record shape is enough.
