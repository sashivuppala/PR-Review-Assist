"""Commit message generation with optional HuggingFace support and safe fallback."""

from __future__ import annotations

import re
from typing import Protocol


class TextGenerator(Protocol):
    def __call__(self, text: str, **kwargs: object) -> list[dict]:
        ...


class CommitMessageGenerator:
    """Generate production-friendly commit messages from PR diffs."""

    def __init__(self, model_name: str = "google/flan-t5-small", enable_transformer: bool = True) -> None:
        self.model_name = model_name
        self._pipeline: TextGenerator | None = None
        self.model_available = False
        if enable_transformer:
            self._pipeline = self._load_pipeline(model_name)
            self.model_available = self._pipeline is not None

    def generate(self, diff: str, existing_messages: list[str] | None = None) -> str:
        prompt = self._build_prompt(diff, existing_messages or [])
        if self._pipeline is not None:
            try:
                result = self._pipeline(prompt, max_new_tokens=48, do_sample=False)
                cleaned = self._clean_message(self._extract_text(result))
                if cleaned:
                    return cleaned
            except Exception:
                self.model_available = False
        return self._fallback_message(diff, existing_messages or [])

    @staticmethod
    def _load_pipeline(model_name: str) -> TextGenerator | None:
        try:
            from transformers import pipeline

            return pipeline("text2text-generation", model=model_name)
        except Exception:
            return None

    @staticmethod
    def _build_prompt(diff: str, existing_messages: list[str]) -> str:
        commits = "; ".join(existing_messages[:5]) if existing_messages else "No existing commit messages supplied"
        return "Write a concise conventional commit message for this pull request.\n" f"Existing commits: {commits}\nDiff:\n{diff[:3500]}"

    @staticmethod
    def _extract_text(result: list[dict]) -> str:
        if not result:
            return ""
        first = result[0]
        return str(first.get("generated_text") or first.get("summary_text") or "")

    @staticmethod
    def _clean_message(text: str) -> str:
        text = re.sub(r"\s+", " ", text).strip().strip('"')
        text = re.sub(r"^(commit message:)\s*", "", text, flags=re.IGNORECASE)
        return text[:120]

    @staticmethod
    def _fallback_message(diff: str, existing_messages: list[str]) -> str:
        files = re.findall(r"^\+\+\+ b/(.+)$", diff, flags=re.MULTILINE)
        added = len([line for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++")])
        deleted = len([line for line in diff.splitlines() if line.startswith("-") and not line.startswith("---")])
        if existing_messages:
            leading = existing_messages[0].strip().rstrip(".")
            if leading and len(leading.split()) >= 3:
                return f"refactor: {leading[:90]}"
        if any("test" in file.lower() for file in files):
            scope = "tests"
        elif files:
            scope = files[0].split("/")[0].replace("_", "-")
        else:
            scope = "pr"
        action = "update"
        if added > deleted * 2:
            action = "add"
        elif deleted > added:
            action = "refactor"
        return f"{action}: improve {scope} changes for review readiness"

