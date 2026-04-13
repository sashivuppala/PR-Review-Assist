"""Runtime configuration for PR Review Assist AI."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str = "PR-Review-Assist-AI"
    model_name: str = os.getenv("PR_REVIEW_MODEL_NAME", "google/flan-t5-small")
    enable_transformer: bool = os.getenv("PR_REVIEW_ENABLE_TRANSFORMER", "false").lower() == "true"
    log_backend: str = os.getenv("PR_REVIEW_LOG_BACKEND", "sqlite")
    sqlite_path: Path = Path(os.getenv("PR_REVIEW_SQLITE_PATH", "artifacts/pr_reviews.db"))
    json_log_path: Path = Path(os.getenv("PR_REVIEW_JSON_LOG_PATH", "artifacts/pr_reviews.jsonl"))
    evaluation_path: Path = Path(os.getenv("PR_REVIEW_EVALUATION_PATH", "evaluation.json"))


settings = Settings()
