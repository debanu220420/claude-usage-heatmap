# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this
project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.0.0] - 2026-12-27

### Added

- `claude-usage-heatmap`: 52-week terminal heatmap over Claude Code transcripts, with
  `--weeks`, `--metric`, `--html`, `--no-color`, `--plain`, and `--version`.
- `--metric` choices: `tokens`, `output`, `messages`, `cost`.
- Quantile-based level thresholds so heavy days do not flatten the grid.
- Self-contained interactive HTML renderer with tooltips, light/dark palette, total,
  active days, longest streak, and best-day stats.
- `claude-usage-statusline`: one-line Claude Code status line with today's tokens,
  7-day total, current streak, a 21-day sparkline, and the active model name.
- Status-line scan cache in `<claude-config>/state/usage-statusline.json` with a
  120-second TTL and mtime-based invalidation.
- `CLAUDE_CONFIG_DIR` override for both commands.
- Library API: `collect`, `render_terminal`, `render_html`, `value_of`, `level_of`,
  `levels`, `fmt_value`, `price_for`.
- MIT licence, contributor docs, security policy, CI workflow, issue and PR templates.

### Notes

- Standard library only; no runtime dependencies.
- Cost figures are estimates from a built-in price table, not billing data.
