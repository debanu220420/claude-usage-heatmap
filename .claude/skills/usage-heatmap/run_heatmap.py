"""Run the heatmap directly from a source checkout."""

from pathlib import Path
import sys

if __name__ == "__main__":
    source_dir = Path(__file__).resolve().parents[3] / "src"
    sys.path.insert(0, str(source_dir))

    from claude_usage_heatmap.heatmap import main

    raise SystemExit(main())
