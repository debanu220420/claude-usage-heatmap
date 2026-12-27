# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| 1.x | yes |

## Reporting a vulnerability

Open a private report through **Security → Advisories → Report a vulnerability** on this
repository rather than a public issue. Include the affected version, a minimal
reproduction, and the impact you believe it has.

Expect an acknowledgement within about a week. This is a single-maintainer project, so
please allow reasonable time before disclosure.

## What counts

- Reading or writing files outside the documented set (transcripts under
  `<claude-config>/projects`, cache under `<claude-config>/state`).
- Any network access, telemetry, or subprocess execution.
- Code execution or injection through a malicious transcript line, model string, or
  crafted `CLAUDE_CONFIG_DIR`.
- Leaking transcript content into the terminal output, HTML file, or status line.

## Design notes for reviewers

- Transcripts are opened read-only with `errors="replace"`; malformed JSON lines are
  skipped, never raised.
- File discovery uses `glob` over a fixed pattern under the resolved config directory.
- HTML output escapes no user text into markup: cell tooltips are built from formatted
  numbers and dates only.
- The status line wraps everything in a bare `except` and returns 0, by design, so a
  crash cannot break a shell prompt.
