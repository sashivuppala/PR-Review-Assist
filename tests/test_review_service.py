from pathlib import Path
from uuid import uuid4

from service import PRReviewService
from utils.config import Settings


def _settings() -> Settings:
    base = Path("artifacts") / "tests" / uuid4().hex
    base.mkdir(parents=True, exist_ok=True)
    return Settings(
        enable_transformer=False,
        sqlite_path=base / "reviews.db",
        json_log_path=base / "reviews.jsonl",
    )


def test_service_returns_required_json_shape() -> None:
    settings = _settings()
    result = PRReviewService(settings).analyze(repo_url="https://github.com/example/repo")

    assert "improved_commit_message" in result
    assert "issues_detected" in result
    assert "suggestions" in result
    assert "code_smells" in result
    assert 0 <= result["quality_score"] <= 1
    assert result["model_mode"] == "rule_fallback"


def test_service_detects_duplicate_and_complexity() -> None:
    settings = _settings()
    result = PRReviewService(settings).analyze(persist=False)
    suggestions = {item["suggestion"] for item in result["suggestions"]}

    assert "reduce nesting" in suggestions
    assert "extract shared helper" in suggestions
    assert result["quality_score"] < 1
