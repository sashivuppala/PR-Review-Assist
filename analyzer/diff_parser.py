"""Utilities for parsing unified diffs and pull request metadata."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass(slots=True)
class ChangedFile:
    """A single file changed in a pull request diff."""

    path: str
    additions: list[str] = field(default_factory=list)
    deletions: list[str] = field(default_factory=list)
    hunks: list[str] = field(default_factory=list)

    @property
    def added_lines(self) -> int:
        return len(self.additions)

    @property
    def deleted_lines(self) -> int:
        return len(self.deletions)

    @property
    def extension(self) -> str:
        return Path(self.path).suffix.lower()


@dataclass(slots=True)
class ParsedPullRequest:
    """Normalized representation of input PR data."""

    repo_url: str | None
    repo_path: str | None
    diff: str
    commit_messages: list[str]
    files: list[ChangedFile]

    @property
    def total_added_lines(self) -> int:
        return sum(file.added_lines for file in self.files)

    @property
    def total_deleted_lines(self) -> int:
        return sum(file.deleted_lines for file in self.files)

    @property
    def total_changed_lines(self) -> int:
        return self.total_added_lines + self.total_deleted_lines


def parse_commit_messages(raw_messages: str | Iterable[str] | None) -> list[str]:
    """Parse commit messages from a string or iterable."""

    if raw_messages is None:
        return []
    if isinstance(raw_messages, str):
        candidates = raw_messages.splitlines()
    else:
        candidates = list(raw_messages)
    return [message.strip() for message in candidates if message and message.strip()]


def parse_unified_diff(diff: str) -> list[ChangedFile]:
    """Parse a unified diff into changed files with additions, deletions, and hunks."""

    files: list[ChangedFile] = []
    current: ChangedFile | None = None
    current_hunk: list[str] = []

    def flush_hunk() -> None:
        nonlocal current_hunk
        if current is not None and current_hunk:
            current.hunks.append("\n".join(current_hunk))
        current_hunk = []

    for line in diff.splitlines():
        if line.startswith("diff --git "):
            flush_hunk()
            parts = line.split()
            path = parts[-1][2:] if len(parts) >= 4 and parts[-1].startswith("b/") else parts[-1]
            current = ChangedFile(path=path)
            files.append(current)
            continue

        if line.startswith("+++ "):
            if current is None:
                path = line[4:].strip()
                if path.startswith("b/"):
                    path = path[2:]
                current = ChangedFile(path=path)
                files.append(current)
            elif line[4:].strip() != "/dev/null":
                path = line[4:].strip()
                current.path = path[2:] if path.startswith("b/") else path
            continue

        if current is None:
            continue

        if line.startswith("@@"):
            flush_hunk()
            current_hunk.append(line)
            continue

        if line.startswith("+") and not line.startswith("+++"):
            value = line[1:]
            current.additions.append(value)
            current_hunk.append(line)
        elif line.startswith("-") and not line.startswith("---"):
            value = line[1:]
            current.deletions.append(value)
            current_hunk.append(line)
        elif current_hunk:
            current_hunk.append(line)

    flush_hunk()
    return files


def parse_pull_request(
    *,
    repo_url: str | None = None,
    repo_path: str | None = None,
    diff: str,
    commit_messages: str | Iterable[str] | None = None,
) -> ParsedPullRequest:
    """Build a normalized PR representation from API or CLI input."""

    return ParsedPullRequest(
        repo_url=repo_url,
        repo_path=repo_path,
        diff=diff,
        commit_messages=parse_commit_messages(commit_messages),
        files=parse_unified_diff(diff),
    )


def simulate_diff() -> str:
    """Return a realistic sample diff for local smoke tests and demos."""

    return """diff --git a/app/orders.py b/app/orders.py
index 1111111..2222222 100644
--- a/app/orders.py
+++ b/app/orders.py
@@ -1,8 +1,42 @@
+def calculate_invoice(order, customer, discounts):
+    total = 0
+    for item in order.items:
+        if item.active:
+            if item.quantity > 0:
+                if item.price > 0:
+                    total += item.price * item.quantity
+    for item in order.items:
+        if item.active:
+            if item.quantity > 0:
+                if item.price > 0:
+                    total += item.price * item.quantity
+    if customer.tier == "gold":
+        total = total * 0.9
+    if discounts:
+        for discount in discounts:
+            if discount.enabled:
+                if discount.kind == "percentage":
+                    total = total * (1 - discount.value)
+                else:
+                    total = total - discount.value
+    return max(total, 0)
+
 def create_order(payload):
-    return Order(**payload)
+    if not payload.get("items"):
+        raise ValueError("items are required")
+    return Order(**payload)
"""
