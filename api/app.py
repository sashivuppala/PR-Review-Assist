"""FastAPI application for PR Review Assist AI."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from service import PRReviewService
from utils.config import settings


class AnalyzePRRequest(BaseModel):
    repo_url: str | None = Field(default=None, description="GitHub repository URL")
    repo_path: str | None = Field(default=None, description="Local repository path")
    diff: str | None = Field(default=None, description="Unified PR diff. A sample diff is used when omitted.")
    commit_messages: list[str] = Field(default_factory=list, description="Existing commit messages")


app = FastAPI(title=settings.app_name, version="1.0.0")
service = PRReviewService(settings)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@app.post("/analyze-pr")
def analyze_pr(request: AnalyzePRRequest) -> dict[str, Any]:
    return service.analyze(
        repo_url=request.repo_url,
        repo_path=request.repo_path,
        diff=request.diff,
        commit_messages=request.commit_messages,
    )

