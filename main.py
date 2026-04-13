"""CLI entry point for PR Review Assist AI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from service import PRReviewService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze a pull request diff and produce review suggestions.")
    parser.add_argument("--repo-url", default=None, help="GitHub repository URL")
    parser.add_argument("--repo-path", default=None, help="Local repository path")
    parser.add_argument("--diff-file", default=None, help="Path to a unified diff file")
    parser.add_argument("--commit-message", action="append", default=[], help="Existing commit message. Repeatable.")
    parser.add_argument("--output", default=None, help="Optional JSON output path")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    diff = Path(args.diff_file).read_text(encoding="utf-8") if args.diff_file else None
    service = PRReviewService()
    result = service.analyze(
        repo_url=args.repo_url,
        repo_path=args.repo_path,
        diff=diff,
        commit_messages=args.commit_message,
    )
    formatted = json.dumps(result, indent=2)
    if args.output:
        Path(args.output).write_text(formatted, encoding="utf-8")
    print(formatted)


if __name__ == "__main__":
    main()
