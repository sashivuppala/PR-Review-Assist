"""Synthetic evaluation pipeline for PR Review Assist AI."""

from __future__ import annotations

from dataclasses import dataclass
import json
import random
from pathlib import Path
from statistics import mean

from service import PRReviewService
from utils.config import settings


@dataclass(slots=True)
class SyntheticPR:
    diff: str
    manual_labels: set[str]


def build_synthetic_dataset(size: int = 75, seed: int = 7) -> list[SyntheticPR]:
    """Generate 50-100 realistic PR cases with manual labels for evaluation."""

    random.seed(seed)
    dataset: list[SyntheticPR] = []
    templates = [_clean_change, _nested_change, _duplicate_change, _large_function_change, _mixed_risk_change]
    for index in range(size):
        template = random.choice(templates)
        diff, labels = template(index)
        dataset.append(SyntheticPR(diff=diff, manual_labels=labels))
    return dataset


def run_evaluation(output_path: Path = settings.evaluation_path, size: int = 75) -> dict:
    service = PRReviewService(settings)
    dataset = build_synthetic_dataset(size=size)
    true_positive = false_positive = false_negative = true_negative = 0
    quality_scores: list[float] = []
    review_minutes_saved: list[float] = []

    all_labels = {"refactor function", "reduce nesting", "optimize loop", "extract shared helper", "add tests and simplify branches"}
    for synthetic in dataset:
        result = service.analyze(diff=synthetic.diff, persist=False)
        predicted = {suggestion["suggestion"] for suggestion in result["suggestions"]}
        quality_scores.append(result["quality_score"])
        review_minutes_saved.append(4.0 + len(result["issues_detected"]) * 1.5 + len(result["code_smells"]) * 1.25)
        for label in all_labels:
            if label in predicted and label in synthetic.manual_labels:
                true_positive += 1
            elif label in predicted and label not in synthetic.manual_labels:
                false_positive += 1
            elif label not in predicted and label in synthetic.manual_labels:
                false_negative += 1
            else:
                true_negative += 1

    precision = true_positive / max(true_positive + false_positive, 1)
    recall = true_positive / max(true_positive + false_negative, 1)
    accuracy = (true_positive + true_negative) / max(true_positive + true_negative + false_positive + false_negative, 1)
    f1 = 2 * precision * recall / max(precision + recall, 1e-9)
    payload = {
        "dataset_size": size,
        "accuracy": round(accuracy, 3),
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1_score": round(f1, 3),
        "avg_time_saved_minutes": round(mean(review_minutes_saved), 2),
        "quality_score_distribution": {
            "min": round(min(quality_scores), 3),
            "max": round(max(quality_scores), 3),
            "avg": round(mean(quality_scores), 3),
        },
        "confusion_counts": {
            "true_positive": true_positive,
            "false_positive": false_positive,
            "false_negative": false_negative,
            "true_negative": true_negative,
        },
    }
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def _clean_change(index: int) -> tuple[str, set[str]]:
    return (
        f"""diff --git a/app/service_{index}.py b/app/service_{index}.py
--- a/app/service_{index}.py
+++ b/app/service_{index}.py
@@ -1,3 +1,6 @@
+def normalize_name(value):
+    return value.strip().lower()
""",
        set(),
    )


def _nested_change(index: int) -> tuple[str, set[str]]:
    body = "\n".join(["+" + "    " * min(i, 5) + f"if condition_{i}:" for i in range(1, 10)])
    return (
        f"""diff --git a/app/nested_{index}.py b/app/nested_{index}.py
--- a/app/nested_{index}.py
+++ b/app/nested_{index}.py
@@ -1,3 +1,14 @@
+def risky_handler(payload):
{body}
+                    return payload
""",
        {"reduce nesting", "add tests and simplify branches"},
    )


def _duplicate_change(index: int) -> tuple[str, set[str]]:
    repeated = "\n".join(
        [
            "+    total = 0",
            "+    for item in items:",
            "+        if item.active:",
            "+            total += item.price",
            "+    total = 0",
            "+    for item in items:",
            "+        if item.active:",
            "+            total += item.price",
        ]
    )
    return (
        f"""diff --git a/app/duplicate_{index}.py b/app/duplicate_{index}.py
--- a/app/duplicate_{index}.py
+++ b/app/duplicate_{index}.py
@@ -1,3 +1,12 @@
+def calculate(items):
{repeated}
+    return total
""",
        {"extract shared helper", "optimize loop"},
    )


def _large_function_change(index: int) -> tuple[str, set[str]]:
    body = "\n".join([f"+    step_{line} = payload.get('{line}', 0)" for line in range(45)])
    return (
        f"""diff --git a/app/large_{index}.py b/app/large_{index}.py
--- a/app/large_{index}.py
+++ b/app/large_{index}.py
@@ -1,3 +1,50 @@
+def build_report(payload):
{body}
+    return payload
""",
        {"refactor function"},
    )


def _mixed_risk_change(index: int) -> tuple[str, set[str]]:
    diff, labels = _nested_change(index)
    return (diff.replace("nested", "mixed"), labels | {"reduce nesting"})


if __name__ == "__main__":
    print(json.dumps(run_evaluation(), indent=2))
