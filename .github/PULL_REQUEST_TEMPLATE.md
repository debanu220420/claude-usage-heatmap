## What this changes

<!-- One or two sentences. Link the issue if there is one. -->

## Why

<!-- The behaviour or question that motivated it. -->

## Checks

- [ ] `pytest` passes locally
- [ ] `python -m compileall -q src tests` is clean
- [ ] No new runtime dependency (`dependencies = []` unchanged)
- [ ] No network access, no writes outside the status-line cache
- [ ] `CHANGELOG.md` updated under `## [Unreleased]`
- [ ] Tests do not read real transcripts (they build a temp `CLAUDE_CONFIG_DIR`)

## Screenshots

<!-- For renderer changes: before and after. Terminal or `--html` output both fine. -->
