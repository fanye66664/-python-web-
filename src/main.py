import argparse
import json
import sys

from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the enterprise web access log analysis pipeline."
    )
    parser.add_argument(
        "--input",
        dest="input_dir",
        default=None,
        help="Input directory containing raw CSV files. Default: archive",
    )
    parser.add_argument(
        "--output",
        dest="output_dir",
        default=None,
        help="Output directory for cleaned data, reports, charts, and logs. Default: output",
    )
    parser.add_argument(
        "--clean-output",
        action="store_true",
        help="Clean generated output subdirectories before running.",
    )
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        summary = run_pipeline(
            input_dir=args.input_dir,
            output_dir=args.output_dir,
            clean_output=args.clean_output,
        )
    except Exception as exc:
        print("Pipeline failed: {}".format(exc), file=sys.stderr)
        return 1

    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
