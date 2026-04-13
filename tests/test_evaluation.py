from pathlib import Path

from evaluation import run_evaluation


def test_evaluation_writes_metrics() -> None:
    output = Path("artifacts/tests/evaluation.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    metrics = run_evaluation(output_path=output, size=50)

    assert output.exists()
    assert metrics["dataset_size"] == 50
    assert 0 <= metrics["accuracy"] <= 1
    assert 0 <= metrics["precision"] <= 1
    assert 0 <= metrics["recall"] <= 1
    assert 0 <= metrics["f1_score"] <= 1
