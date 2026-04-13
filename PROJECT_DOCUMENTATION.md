# PR-Review-Assist-AI: Project Documentation

## 1. Executive Summary

PR-Review-Assist-AI is an AI-powered code review assistant designed to help teams review GitHub pull requests faster and more consistently.

When a developer submits a pull request, the system reads the code changes, identifies risky patterns, suggests improvements, generates a better commit message, and gives an overall quality score between `0` and `1`.

In simple terms, it acts like an intelligent first-pass reviewer. It does not replace human reviewers, but it helps them focus on the most important parts of the change.

## 2. What Problem It Solves

Software teams spend a lot of time reviewing pull requests. Reviewers often need to check:

- Whether the code is too complex.
- Whether functions are too large.
- Whether similar code is repeated.
- Whether the change is risky.
- Whether the commit message clearly explains the work.

This system automates those checks and produces a structured report that can be used in GitHub workflows, dashboards, or engineering quality reports.

## 3. Non-Technical Explanation

Imagine a pull request as a document where a developer says, "Here are the changes I want to add to the project."

PR-Review-Assist-AI reads that document and answers:

- What files changed?
- What code was added or removed?
- Does the code look easy or hard to maintain?
- Are there repeated sections that should be simplified?
- Are there large functions that should be split into smaller parts?
- Is the commit message clear enough?
- How risky does this change look?

The system then returns a report like this:

```json
{
  "improved_commit_message": "add: improve app changes for review readiness",
  "issues_detected": [
    {
      "type": "high_complexity",
      "message": "Added code has cyclomatic complexity signal of 14",
      "suggestion": "reduce nesting"
    }
  ],
  "suggestions": [
    {
      "suggestion": "reduce nesting",
      "reason": "Many branches in one diff make behavior harder to reason about."
    }
  ],
  "code_smells": [
    {
      "type": "duplicate_code",
      "confidence": 0.8
    }
  ],
  "quality_score": 0.63
}
```

The quality score is similar to a health score:

- `0.80 - 1.00`: Low risk, generally healthy.
- `0.60 - 0.79`: Medium risk, should be reviewed carefully.
- `0.00 - 0.59`: High risk, likely needs refactoring or stronger tests.

## 4. Technical Overview

The system is built as a modular Python application with these major layers:

- Diff parsing layer
- NLP commit message generation layer
- Code review analysis layer
- Code smell detection layer
- Risk and quality scoring layer
- Logging and dashboard layer
- API and CLI interfaces
- Evaluation pipeline

The project structure is:

```text
PR-Review-Assist-AI/
├── api/
│   └── app.py
├── analyzer/
│   ├── diff_parser.py
│   ├── code_smell.py
│   └── reviewer.py
├── model/
│   └── nlp_model.py
├── utils/
│   ├── config.py
│   └── logging_store.py
├── tests/
├── dashboard.py
├── evaluation.py
├── evaluation.json
├── main.py
├── requirements.txt
├── requirements-ml.txt
├── service.py
└── README.md
```

## 5. Architecture

```mermaid
flowchart TD
    A["User, CLI, API, or Dashboard"] --> B["PRReviewService"]
    B --> C["Diff Parser"]
    B --> D["Commit Message Generator"]
    B --> E["Code Review Analyzer"]
    E --> F["Code Smell Detector"]
    E --> G["Risk and Quality Scoring"]
    B --> H["SQLite and JSONL Logger"]
    H --> I["Streamlit Dashboard"]
    B --> J["Structured JSON Response"]
    K["Synthetic Evaluation Pipeline"] --> B
    K --> L["evaluation.json"]
```

The central class is `PRReviewService` in `service.py`. It coordinates all major system steps:

1. Accept the repository URL, local path, diff, and commit messages.
2. Parse the diff into changed files and added/deleted lines.
3. Generate an improved commit message.
4. Analyze the changed code for issues.
5. Detect code smells.
6. Compute the quality score.
7. Log the result.
8. Return structured JSON.

## 6. Module-by-Module Explanation

## 6.1 `analyzer/diff_parser.py`

This module converts a unified Git diff into structured Python objects.

Important classes:

- `ChangedFile`: represents one changed file.
- `ParsedPullRequest`: represents the full pull request input.

Important functions:

- `parse_unified_diff(diff)`: extracts changed files, additions, deletions, and hunks.
- `parse_commit_messages(raw_messages)`: normalizes commit messages.
- `parse_pull_request(...)`: builds a complete parsed pull request object.
- `simulate_diff()`: provides a built-in sample diff for demos and smoke tests.

Why this matters:

The rest of the system should not work with raw text if it can avoid it. This parser turns noisy diff text into clean data structures.

## 6.2 `model/nlp_model.py`

This module generates improved commit messages.

It supports two modes:

- Transformer mode using HuggingFace `transformers`.
- Rule-based fallback mode.

By default, transformer mode is disabled so the application starts quickly and works in environments without large ML dependencies.

The main class is:

- `CommitMessageGenerator`

The generator tries to use a text-to-text model such as `google/flan-t5-small`. If the model is unavailable or fails, the system safely falls back to deterministic rules.

Example fallback output:

```text
add: improve app changes for review readiness
```

Why this matters:

Production systems should not fail just because an ML model cannot load. The fallback mode keeps the product usable.

## 6.3 `analyzer/code_smell.py`

This module detects maintainability problems known as code smells.

Detected smells include:

- Long methods
- Large classes
- Duplicate code
- ML-style complexity risk

The detector is hybrid:

- Rule-based checks identify clear patterns.
- A lightweight logistic scoring function estimates maintainability risk based on branch density, nesting depth, and line length.

Important class:

- `CodeSmellDetector`

Important output object:

- `CodeSmell`

Each smell includes:

- Type
- File
- Severity
- Message
- Explanation
- Confidence score
- Optional line hint

Why this matters:

The system does not only say that something is wrong. It explains why the suggestion exists, which makes it easier for developers and managers to trust the output.

## 6.4 `analyzer/reviewer.py`

This module performs the main review analysis.

It detects:

- Large functions
- High complexity
- Deep nesting
- Repeated loop patterns

It also converts issues and smells into practical suggestions such as:

- `refactor function`
- `reduce nesting`
- `optimize loop`
- `extract shared helper`
- `add tests and simplify branches`

Important classes:

- `ReviewIssue`
- `ReviewResult`
- `CodeReviewAnalyzer`

The quality score is calculated by subtracting penalties from `1.0`.

Penalty factors include:

- Diff size
- Number of issues
- Severity of code smells
- Number of changed files

This produces a final score between `0.0` and `1.0`.

## 6.5 `service.py`

This is the orchestration layer.

The main class is:

- `PRReviewService`

This service is used by:

- FastAPI
- CLI
- Streamlit dashboard
- Evaluation pipeline
- Tests

Keeping this logic in one service avoids duplicated behavior across different entry points.

## 6.6 `api/app.py`

This file exposes the system as a FastAPI web service.

Endpoints:

- `GET /health`
- `POST /analyze-pr`

Example request:

```json
{
  "repo_url": "https://github.com/example/repo",
  "diff": "diff --git a/app.py b/app.py\n...",
  "commit_messages": ["add order validation"]
}
```

Example response includes:

- Improved commit message
- Issues detected
- Suggestions
- Code smells
- Quality score
- Metadata
- Model mode

## 6.7 `main.py`

This is the command-line interface.

It allows a user to run:

```powershell
python main.py --diff-file pr.diff --output analysis.json
```

If no diff is supplied, the CLI uses the simulated diff so the system can be tested immediately.

## 6.8 `dashboard.py`

This is the Streamlit dashboard.

It shows:

- Number of PRs analyzed
- Average quality score
- Total detected issues
- Total suggestions
- Quality score trends over time
- Issue trends over time
- Suggestions breakdown
- Recent review table

The dashboard reads from the same logs created by API and CLI analysis.

## 6.9 `utils/logging_store.py`

This module stores review results.

It supports:

- SQLite logging
- JSONL logging

SQLite is useful for dashboard metrics and querying. JSONL is useful for audit logs and external processing.

## 6.10 `evaluation.py`

This module simulates a dataset of pull requests and evaluates the system.

It generates synthetic PRs with known manual labels, then compares system suggestions against those labels.

Metrics produced:

- Accuracy
- Precision
- Recall
- F1 score
- Average estimated time saved
- Quality score distribution
- Confusion counts

The output is written to `evaluation.json`.

## 7. API Contract

Endpoint:

```http
POST /analyze-pr
```

Input:

```json
{
  "repo_url": "https://github.com/example/repo",
  "repo_path": null,
  "diff": "diff --git a/file.py b/file.py\n...",
  "commit_messages": ["initial implementation"]
}
```

Output:

```json
{
  "improved_commit_message": "add: improve app changes for review readiness",
  "issues_detected": [],
  "suggestions": [],
  "code_smells": [],
  "quality_score": 0.82,
  "metadata": {
    "files_changed": 1,
    "lines_added": 20,
    "lines_deleted": 4,
    "risk_level": "low"
  },
  "repo_url": "https://github.com/example/repo",
  "repo_path": null,
  "analyzed_at": "2026-04-13T01:20:58.351111+00:00",
  "model_mode": "rule_fallback"
}
```

## 8. Current Results

The evaluation pipeline was run with `75` simulated pull requests.

Current `evaluation.json` results:

```json
{
  "dataset_size": 75,
  "accuracy": 0.973,
  "precision": 1.0,
  "recall": 0.9,
  "f1_score": 0.947,
  "avg_time_saved_minutes": 6.53,
  "quality_score_distribution": {
    "min": 0.813,
    "max": 0.998,
    "avg": 0.877
  },
  "confusion_counts": {
    "true_positive": 90,
    "false_positive": 0,
    "false_negative": 10,
    "true_negative": 275
  }
}
```

Plain-English interpretation:

- The system is conservative and avoids making many incorrect suggestions.
- Precision is high, meaning suggestions are usually relevant when the system makes them.
- Recall is strong, meaning the system catches most manually expected suggestions.
- The average simulated time saved is about `6.53` minutes per pull request.

Developer interpretation:

- The synthetic label space contains five suggestion categories.
- Precision of `1.0` means no false positives were observed in this synthetic run.
- Recall of `0.9` means the system missed some expected suggestions, mostly from intentionally conservative thresholds.
- F1 score of `0.947` indicates a strong balance between precision and recall for the simulated dataset.

## 9. Production Readiness Features

The system includes several production-style features:

- Modular architecture
- API-first design
- CLI support
- Dashboard support
- Structured JSON output
- SQLite and JSONL logging
- Explainable suggestions
- Deterministic fallback when ML model loading fails
- Synthetic evaluation pipeline
- Unit tests
- Configurable runtime settings
- Optional ML dependency installation

## 10. How to Run

Install core dependencies:

```powershell
python -m pip install -r requirements.txt
```

Run tests:

```powershell
python -m pytest -q tests
```

Run CLI:

```powershell
python main.py
```

Run API:

```powershell
python -m uvicorn api.app:app --reload
```

Run dashboard:

```powershell
python -m streamlit run dashboard.py
```

Run evaluation:

```powershell
python evaluation.py
```

Enable optional transformer model:

```powershell
python -m pip install -r requirements-ml.txt
$env:PR_REVIEW_ENABLE_TRANSFORMER="true"
```

## 11. How a GitHub Workflow Could Use It

In a future GitHub Actions integration, the workflow could:

1. Trigger on pull request open or update.
2. Fetch the PR diff.
3. Send the diff to `POST /analyze-pr`.
4. Receive structured JSON.
5. Add a PR comment with suggestions and quality score.
6. Optionally block merging if the quality score is below a team-defined threshold.

Example policy:

- Score above `0.80`: allow normal review.
- Score between `0.60` and `0.80`: request careful review.
- Score below `0.60`: require refactoring or additional tests before approval.

## 12. Limitations

Current limitations:

- The evaluation dataset is synthetic, not based on real historical pull requests.
- The code analyzer is intentionally lightweight and does not build full language ASTs.
- Transformer-based commit generation is optional and disabled by default.
- GitHub API integration is not yet implemented directly.
- The quality score is heuristic and should be calibrated using real team data.

## 13. Recommended Next Steps

For a stronger production version:

- Add GitHub API authentication and live PR fetching.
- Add AST-based analysis for Python, JavaScript, and Java.
- Store historical review outcomes for model calibration.
- Add GitHub Actions support.
- Add reviewer assignment recommendations.
- Train or fine-tune the ML scoring model on real pull request review data.
- Add severity thresholds configurable per repository.

## 14. Final Summary

PR-Review-Assist-AI is a complete, working foundation for intelligent pull request review automation.

For non-technical stakeholders, it provides an easy way to understand code risk and engineering quality trends.

For developers, it provides structured analysis, explainable recommendations, API integration points, dashboard observability, test coverage, and a clear path toward deeper GitHub workflow automation.
