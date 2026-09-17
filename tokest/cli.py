"""Command line interface for token estimation reports."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tokest import db
from tokest.core import HEURISTICS, RunSummary, build_summary


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(prog="tokest", description="Estimate token counts for text files.")
    parser.add_argument("path", nargs="?", default=".", type=Path, help="file or directory to scan")
    parser.add_argument("--model", default="heuristic-v1", choices=sorted(HEURISTICS))
    parser.add_argument("--json", action="store_true", help="emit JSON instead of text")
    parser.add_argument("--top", type=int, default=0, metavar="N", help="show only the N largest files")
    parser.add_argument("--db", type=Path, help="record the run in this SQLite database")
    parser.add_argument("--backup", type=Path, help="write a backup of the run database")
    return parser


def format_text(summary: RunSummary, top: int) -> str:
    """Render a compact text report."""
    lines = [
        f"model: {summary.model}",
        f"root: {summary.root}",
        f"files: {len(summary.files)}",
        f"tokens: {summary.total_tokens}",
    ]
    selected = summary.files
    if top > 0:
        selected = sorted(summary.files, key=lambda item: item.tokens, reverse=True)[:top]
    for item in selected:
        lines.append(f"{item.tokens:>7}  {item.path}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run a scan and print or persist the result."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.top < 0:
        parser.error("--top must be zero or greater")
    if args.backup and not args.db:
        parser.error("--backup requires --db")
    summary = build_summary(args.path, args.model)
    if args.db:
        conn = db.connect(args.db)
        try:
            db.init_db(conn)
            db.record_run(conn, summary)
            if args.backup:
                db.backup_database(conn, args.backup)
        finally:
            conn.close()
    if args.json:
        print(json.dumps(summary.as_dict(), indent=2))
    else:
        print(format_text(summary, args.top))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
