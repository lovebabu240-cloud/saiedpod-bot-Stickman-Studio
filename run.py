"""Command-line entrypoint for Stickman Studio production runs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from automation.pipeline_runner import PipelineRunner


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate and optionally upload a Stickman Studio video.")
    parser.add_argument("--topic", help="Topic to use (defaults to STICKMAN_TOPIC).")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Render the video and narration without uploading to YouTube.",
    )
    args = parser.parse_args(argv)

    result = PipelineRunner().run(topic=args.topic, dry_run=args.dry_run)
    output_dir = Path("artifacts")
    output_dir.mkdir(parents=True, exist_ok=True)
    result_path = output_dir / "run_result.json"
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"Run report written to: {result_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
