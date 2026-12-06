"""Command line for Gulf Project Radar."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

from gulf_radar import __version__
from gulf_radar.config import find_root, load_dotenv
from gulf_radar.pipeline import build_site, collect, digest, extract, run_pipeline


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use YYYY-MM-DD") from exc


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", type=Path, default=None, help="Project root (default: auto-detect)")
    mode = common.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="Use the bundled sample and do not call the API")
    mode.add_argument("--live", action="store_true", help="Call the Grok API (requires XAI_API_KEY)")

    parser = argparse.ArgumentParser(
        prog="radar",
        description="Gulf Project Radar — industrial construction signals for Saudi Arabia and Oman.",
    )
    parser.add_argument("--version", action="version", version=f"gulf-project-radar {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("collect", parents=[common], help="Collect RSS items and, in live mode, X posts")
    sub.add_parser("extract", parents=[common], help="Extract project records and deduplicate them")
    digest_parser = sub.add_parser("digest", parents=[common], help="Write a weekly Markdown digest")
    digest_parser.add_argument("--date", type=_parse_date, default=None, help="Week-ending date (YYYY-MM-DD)")
    sub.add_parser("build-site", parents=[common], help="Build the static dashboard into docs/")
    pipeline = sub.add_parser("pipeline", parents=[common], help="Collect, extract, digest, and build the site")
    pipeline.add_argument("--date", type=_parse_date, default=None, help="Week-ending date (YYYY-MM-DD)")
    return parser


def resolve_demo(args: argparse.Namespace, root: Path) -> bool:
    load_dotenv(root)
    if args.demo:
        return True
    if args.live:
        if not os.getenv("XAI_API_KEY"):
            raise SystemExit("XAI_API_KEY is not set. Add it to .env, or run with --demo.")
        return False
    demo = not bool(os.getenv("XAI_API_KEY"))
    if demo:
        print("XAI_API_KEY is not set. Running in demo mode on the bundled sample.")
    return demo


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = (args.root or find_root()).resolve()
    try:
        demo = resolve_demo(args, root)
        if args.command == "collect":
            collect(root, demo=demo)
        elif args.command == "extract":
            extract(root, demo=demo)
        elif args.command == "digest":
            digest(root, demo=demo, on=args.date)
        elif args.command == "build-site":
            build_site(root, demo=demo)
        elif args.command == "pipeline":
            run_pipeline(root, demo=demo, on=args.date)
        else:
            parser.error(f"Unknown command {args.command}")
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
