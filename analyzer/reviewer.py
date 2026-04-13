"""Code review analyzer and quality scoring."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re

from analyzer.code_smell import CodeSmell, CodeSmellDetector
from analyzer.diff_parser import ParsedPullRequest


@dataclass(slots=True)
class ReviewIssue:
    """A code review issue detected in a PR."""

    type: str
    file: str
    severity: str
    message: str
    suggestion: str
    explanation: str
    line_hint: int | None = None


@dataclass(slots=True)
class ReviewResult:
    """Structured output for a complete PR review."""

    improved_commit_message: str
    issues_detected: list[dict]
    suggestions: list[dict]
    code_smells: list[dict]
    quality_score: float
    metadata: dict


class CodeReviewAnalyzer:
    """Analyze parsed PRs for complexity, duplication, and review recommendations."""

    branch_pattern = re.compile(r"\b(if|elif|else if|for|while|switch|case|catch|except|&&|\|\|)\b")
    loop_pattern = re.compile(r"\b(for|while)\b")

    def __init__(self, smell_detector: CodeSmellDetector | None = None) -> None:
        self.smell_detector = smell_detector or CodeSmellDetector()

    def analyze(self, pr: ParsedPullRequest, improved_commit_message: str) -> ReviewResult:
        issues: list[ReviewIssue] = []
        smells = self.smell_detector.detect(pr.files)

        for changed_file in pr.files:
            issues.extend(self._detect_large_functions(changed_file.path, changed_file.additions))
            issues.extend(self._detect_complexity(changed_file.path, changed_file.additions))
            issues.extend(self._detect_nested_logic(changed_file.path, changed_file.additions))
            issues.extend(self._detect_loop_optimizations(changed_file.path, changed_file.additions))

        quality_score = self._score_quality(pr, issues, smells)
        suggestions = self._build_suggestions(issues, smells)
        metadata = {
            "files_changed": len(pr.files),
            "lines_added": pr.total_added_lines,
            "lines_deleted": pr.total_deleted_lines,
            "risk_level": self._risk_level(quality_score),
        }
        return ReviewResult(
            improved_commit_message=improved_commit_message,
            issues_detected=[asdict(issue) for issue in issues],
            suggestions=suggestions,
            code_smells=[asdict(smell) for smell in smells],
            quality_score=quality_score,
            metadata=metadata,
        )

    def _detect_large_functions(self, path: str, lines: list[str]) -> list[ReviewIssue]:
        issues: list[ReviewIssue] = []
        current_line: int | None = None
        current_count = 0
        for index, line in enumerate(lines, start=1):
            if re.search(r"^\s*(def|function|async\s+def)\s+\w+", line):
                if current_line and current_count > 35:
                    issues.append(self._issue_large_function(path, current_line, current_count))
                current_line = index
                current_count = 1
            elif current_line and line.strip():
                current_count += 1
        if current_line and current_count > 35:
            issues.append(self._issue_large_function(path, current_line, current_count))
        return issues

    def _detect_complexity(self, path: str, lines: list[str]) -> list[ReviewIssue]:
        complexity = sum(1 for line in lines if self.branch_pattern.search(line))
        if complexity < 8:
            return []
        return [
            ReviewIssue(
                type="high_complexity",
                file=path,
                severity="high" if complexity >= 14 else "medium",
                message=f"Added code has cyclomatic complexity signal of {complexity}",
                suggestion="reduce nesting",
                explanation=(
                    "Many branches in one diff make behavior harder to reason about. Consider guard clauses, "
                    "strategy objects, or smaller functions around each decision path."
                ),
            )
        ]

    def _detect_nested_logic(self, path: str, lines: list[str]) -> list[ReviewIssue]:
        max_indent = max(((len(line) - len(line.lstrip(" "))) // 4 for line in lines if line.strip()), default=0)
        if max_indent < 4:
            return []
        return [
            ReviewIssue(
                type="deep_nesting",
                file=path,
                severity="medium",
                message=f"Nested logic reaches {max_indent} indentation levels",
                suggestion="reduce nesting",
                explanation="Deep nesting hides exit conditions and increases the chance of missed edge cases.",
            )
        ]

    def _detect_loop_optimizations(self, path: str, lines: list[str]) -> list[ReviewIssue]:
        loop_count = sum(1 for line in lines if self.loop_pattern.search(line))
        repeated_iteration = loop_count >= 3 and len({line.strip() for line in lines if self.loop_pattern.search(line)}) < loop_count
        if not repeated_iteration:
            return []
        return [
            ReviewIssue(
                type="loop_efficiency",
                file=path,
                severity="medium",
                message="Repeated loop patterns found in added code",
                suggestion="optimize loop",
                explanation="Repeated traversal over similar data may be merged or extracted to reduce runtime and review complexity.",
            )
        ]

    @staticmethod
    def _issue_large_function(path: str, line: int, count: int) -> ReviewIssue:
        return ReviewIssue(
            type="large_function",
            file=path,
            severity="high" if count > 60 else "medium",
            message=f"Function spans {count} added lines",
            suggestion="refactor function",
            explanation="Split the function by responsibility so reviewers can validate smaller behavior units.",
            line_hint=line,
        )

    @staticmethod
    def _build_suggestions(issues: list[ReviewIssue], smells: list[CodeSmell]) -> list[dict]:
        suggestions: list[dict] = []
        seen: set[tuple[str, str]] = set()
        for issue in issues:
            key = (issue.file, issue.suggestion)
            if key in seen:
                continue
            seen.add(key)
            suggestions.append({"file": issue.file, "suggestion": issue.suggestion, "reason": issue.explanation, "severity": issue.severity})
        for smell in smells:
            suggestion = {
                "long_method": "refactor function",
                "large_class": "split class",
                "duplicate_code": "extract shared helper",
                "ml_complexity_risk": "add tests and simplify branches",
            }.get(smell.type, "review maintainability")
            key = (smell.file, suggestion)
            if key in seen:
                continue
            seen.add(key)
            suggestions.append({"file": smell.file, "suggestion": suggestion, "reason": smell.explanation, "severity": smell.severity})
        return suggestions

    @staticmethod
    def _score_quality(pr: ParsedPullRequest, issues: list[ReviewIssue], smells: list[CodeSmell]) -> float:
        diff_penalty = min(0.22, pr.total_changed_lines / 900)
        issue_penalty = min(0.35, len(issues) * 0.055)
        smell_penalty = min(0.35, sum({"low": 0.03, "medium": 0.065, "high": 0.11}.get(smell.severity, 0.05) for smell in smells))
        churn_penalty = min(0.08, max(0, len(pr.files) - 5) * 0.01)
        score = 1.0 - diff_penalty - issue_penalty - smell_penalty - churn_penalty
        return round(max(0.0, min(1.0, score)), 3)

    @staticmethod
    def _risk_level(score: float) -> str:
        if score >= 0.8:
            return "low"
        if score >= 0.6:
            return "medium"
        return "high"
