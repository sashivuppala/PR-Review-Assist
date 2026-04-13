"""Application service that orchestrates parsing, NLP, review, scoring, and logging."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any

from analyzer.diff_parser import parse_pull_request, simulate_diff
from analyzer.reviewer import CodeReviewAnalyzer
from model.nlp_model import CommitMessageGenerator
from utils.config import Settings, settings
from utils.logging_store import ReviewLogger


class PRReviewService:
    """High-level analysis service used by API, CLI, dashboard, and evaluation."""

    def __init__(self, config: Settings = settings) -> None:
        self.config = config
        self.commit_generator = CommitMessageGenerator(
            model_name=config.model_name,
            enable_transformer=config.enable_transformer,
        )
        self.reviewer = CodeReviewAnalyzer()
        self.logger = ReviewLogger(config.sqlite_path, config.json_log_path, config.log_backend)

    def analyze(
        self,
        *,
        repo_url: str | None = None,
        repo_path: str | None = None,
        diff: str | None = None,
        commit_messages: list[str] | str | None = None,
        persist: bool = True,
    ) -> dict[str, Any]:
        source_diff = diff or simulate_diff()
        pr = parse_pull_request(repo_url=repo_url, repo_path=repo_path, diff=source_diff, commit_messages=commit_messages)
        improved_message = self.commit_generator.generate(pr.diff, pr.commit_messages)
        result = self.reviewer.analyze(pr, improved_message)
        payload = asdict(result)
        payload.update(
            {
                "repo_url": repo_url,
                "repo_path": repo_path,
                "analyzed_at": datetime.now(timezone.utc).isoformat(),
                "model_mode": "transformer" if self.commit_generator.model_available else "rule_fallback",
            }
        )
        if persist:
            self.logger.log(payload)
        return payload
