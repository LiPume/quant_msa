"""Command-line entry point for the local research pipeline."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from quant_msa.pipeline import run_research_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="quant_msa")
    subparsers = parser.add_subparsers(dest="command", required=True)
    generate = subparsers.add_parser("generate-targets", help="generate corrected Top30 CSV")
    generate.add_argument("--as-of", help="requested YYYY-MM-DD; defaults to latest common date")
    generate.add_argument(
        "--output", type=Path, default=Path("targets/latest_targets.csv"), help="CSV path"
    )
    generate.add_argument(
        "--refresh-data", action="store_true", help="ignore cache and refresh remote data"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    if args.command == "generate-targets":
        result = run_research_pipeline(
            as_of=args.as_of,
            output_path=args.output,
            refresh_data=args.refresh_data,
        )
        print(
            f"generated {len(result.targets)} targets at {result.output_path} "
            f"as_of={result.as_of} regime={result.regime} "
            f"phase={result.regime_phase} first_round={result.first_round_count}"
        )
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
