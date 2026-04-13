"""Hybrid rule and lightweight ML-style code smell detection."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
import re

from analyzer.diff_parser import ChangedFile


@dataclass(slots=True)
class CodeSmell:
    """A detected code smell with explainability details."""

    type: str
    file: str
    severity: str
    message: str
    explanation: str
    confidence: float
    line_hint: int | None = None


class CodeSmellDetector:
    """Detect code smells using deterministic rules plus a probabilistic score."""

    function_pattern = re.compile(r"^\s*(def|function|async\s+def|public|private|protected)\s+[\w<>,\s\[\]]*[\w_]+\s*\(")
    class_pattern = re.compile(r"^\s*(class|interface)\s+\w+")
    branch_pattern = re.compile(r"\b(if|elif|else if|for|while|case|catch|except|&&|\|\|)\b")

    def __init__(
        self,
        long_method_threshold: int = 35,
        large_class_threshold: int = 120,
        duplicate_min_repetitions: int = 2,
    ) -> None:
        self.long_method_threshold = long_method_threshold
        self.large_class_threshold = large_class_threshold
        self.duplicate_min_repetitions = duplicate_min_repetitions

    def detect(self, files: list[ChangedFile]) -> list[CodeSmell]:
        smells: list[CodeSmell] = []
        for changed_file in files:
            added = changed_file.additions
            smells.extend(self._detect_long_methods(changed_file.path, added))
            smells.extend(self._detect_large_classes(changed_file.path, added))
            smells.extend(self._detect_duplicate_blocks(changed_file.path, added))
            smells.extend(self._detect_ml_risk_smells(changed_file.path, added))
        return smells

    def _detect_long_methods(self, path: str, lines: list[str]) -> list[CodeSmell]:
        smells: list[CodeSmell] = []
        active_function: tuple[int, str] | None = None
        active_count = 0

        for index, line in enumerate(lines, start=1):
            if self.function_pattern.search(line):
                if active_function and active_count > self.long_method_threshold:
                    smells.append(self._long_method(path, active_function[0], active_count))
                active_function = (index, line.strip())
                active_count = 1
            elif active_function and line.strip():
                active_count += 1

        if active_function and active_count > self.long_method_threshold:
            smells.append(self._long_method(path, active_function[0], active_count))
        return smells

    def _detect_large_classes(self, path: str, lines: list[str]) -> list[CodeSmell]:
        smells: list[CodeSmell] = []
        active_class_line: int | None = None
        active_count = 0
        for index, line in enumerate(lines, start=1):
            if self.class_pattern.search(line):
                if active_class_line and active_count > self.large_class_threshold:
                    smells.append(self._large_class(path, active_class_line, active_count))
                active_class_line = index
                active_count = 1
            elif active_class_line and line.strip():
                active_count += 1

        if active_class_line and active_count > self.large_class_threshold:
            smells.append(self._large_class(path, active_class_line, active_count))
        return smells

    def _detect_duplicate_blocks(self, path: str, lines: list[str]) -> list[CodeSmell]:
        normalized = [
            re.sub(r"\s+", " ", line.strip())
            for line in lines
            if line.strip() and not line.strip().startswith(("#", "//", "*"))
        ]
        windows = ["\n".join(normalized[index : index + 4]) for index in range(max(len(normalized) - 3, 0))]
        counts = Counter(windows)
        duplicate_count = sum(1 for block, count in counts.items() if block and count >= self.duplicate_min_repetitions)
        if duplicate_count == 0:
            return []
        confidence = min(0.95, 0.6 + duplicate_count * 0.1)
        return [
            CodeSmell(
                type="duplicate_code",
                file=path,
                severity="medium",
                message="Repeated code block detected",
                explanation=(
                    "The added diff contains repeated four-line blocks. Extracting the common behavior "
                    "into a helper reduces review surface and future bug drift."
                ),
                confidence=confidence,
            )
        ]

    def _detect_ml_risk_smells(self, path: str, lines: list[str]) -> list[CodeSmell]:
        if not lines:
            return []
        complexity_hits = sum(1 for line in lines if self.branch_pattern.search(line))
        nesting_hits = sum(max(0, (len(line) - len(line.lstrip(" "))) // 4 - 2) for line in lines)
        avg_line_length = sum(len(line) for line in lines) / len(lines)
        features = 0.09 * complexity_hits + 0.07 * nesting_hits + 0.015 * max(avg_line_length - 80, 0)
        probability = 1 / (1 + math.exp(-(features - 1.1)))
        if probability < 0.65:
            return []
        return [
            CodeSmell(
                type="ml_complexity_risk",
                file=path,
                severity="medium" if probability < 0.82 else "high",
                message="ML-style smell score indicates elevated maintainability risk",
                explanation=(
                    "A lightweight logistic scorer combined nesting depth, branch density, and long-line "
                    "pressure. The pattern suggests this code may become hard to test or review."
                ),
                confidence=round(probability, 3),
            )
        ]

    @staticmethod
    def _long_method(path: str, line: int, count: int) -> CodeSmell:
        return CodeSmell(
            type="long_method",
            file=path,
            severity="high" if count > 60 else "medium",
            message=f"Method spans {count} added lines",
            explanation="Long methods usually mix responsibilities and make defects harder to isolate.",
            confidence=min(0.98, 0.65 + count / 150),
            line_hint=line,
        )

    @staticmethod
    def _large_class(path: str, line: int, count: int) -> CodeSmell:
        return CodeSmell(
            type="large_class",
            file=path,
            severity="high",
            message=f"Class spans {count} added lines",
            explanation="Large classes tend to accumulate unrelated responsibilities and slow down reviews.",
            confidence=min(0.98, 0.7 + count / 250),
            line_hint=line,
        )
