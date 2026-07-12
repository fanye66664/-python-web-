import argparse
import json
import sys
import webbrowser

from src.config import DEFAULT_INPUT_DIR, DEFAULT_OUTPUT_DIR, PROJECT_ROOT
from src.pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Clean output, run analysis, and open index.html."
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Run analysis without opening index.html. Useful for testing.",
    )
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    try:
        summary = run_pipeline(
            input_dir=str(DEFAULT_INPUT_DIR),
            output_dir=str(DEFAULT_OUTPUT_DIR),
            clean_output=True,
        )
    except Exception as exc:
        print("Analysis failed: {}".format(exc), file=sys.stderr)
        return 1

    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))

    index_path = PROJECT_ROOT / "index.html"
    if not args.no_open:
        if not index_path.exists():
            print("index.html not found: {}".format(index_path), file=sys.stderr)
            return 1
        webbrowser.open_new_tab(index_path.resolve().as_uri())
        print("Opened {}".format(index_path))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
