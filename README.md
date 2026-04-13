# PR-Review-Assist-AI

Production-style AI-assisted pull request review system for GitHub-style diffs. It parses changed files, commit messages, and unified diffs, then returns explainable suggestions, code smells, and a 0-1 quality score.

## What It Does

- Accepts a GitHub repository URL or local repo path plus a pull request diff.
- Generates an improved commit message with an optional HuggingFace transformer pipeline.
- Falls back to deterministic rule-based commit messages when model loading fails or is disabled.
- Detects large functions, high complexity, deep nesting, duplicate code, long methods, large classes, and ML-style maintainability risk.
- Logs analysis results to SQLite and JSONL for dashboarding and auditability.
- Provides FastAPI, CLI, Streamlit dashboard, tests, and synthetic evaluation.

## Project Structure

```text
pr-review-assist-ai/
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
├── main.py
├── requirements.txt
└── README.md
```

## Setup

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements.txt
```

The transformer model is disabled by default for fast local startup. Install optional ML dependencies and enable it with:

```powershell
.\.venv\Scripts\python -m pip install -r requirements-ml.txt
$env:PR_REVIEW_ENABLE_TRANSFORMER="true"
```

## API

Start the API:

```powershell
.\.venv\Scripts\python -m uvicorn api.app:app --reload
```

Analyze a PR:

```http
POST /analyze-pr
Content-Type: application/json

{
  "repo_url": "https://github.com/example/repo",
  "diff": "diff --git a/app.py b/app.py\n...",
  "commit_messages": ["add order logic"]
}
```

Example response:

```json
{
  "improved_commit_message": "add: improve app changes for review readiness",
  "issues_detected": [],
  "suggestions": [],
  "code_smells": [],
  "quality_score": 0.82
}
```

## CLI

Run against the built-in simulated PR:

```powershell
.\.venv\Scripts\python main.py
```

Run against a diff file:

```powershell
.\.venv\Scripts\python main.py --repo-url https://github.com/example/repo --diff-file pr.diff --output analysis.json
```

## Dashboard

```powershell
.\.venv\Scripts\python -m streamlit run dashboard.py
```

The dashboard shows:

- Number of PRs analyzed
- Average quality score
- Detected issues count
- Suggestions breakdown
- Quality and issue trends over time

## Evaluation

Generate a 50-100 PR synthetic dataset and write `evaluation.json`:

```powershell
.\.venv\Scripts\python evaluation.py
```

The evaluation reports:

- Accuracy
- Precision
- Recall
- F1 score
- Estimated review time saved
- Quality score distribution

## Configuration

Environment variables:

- `PR_REVIEW_ENABLE_TRANSFORMER`: `true` to load HuggingFace text2text generation.
- `PR_REVIEW_MODEL_NAME`: defaults to `google/flan-t5-small`.
- `PR_REVIEW_LOG_BACKEND`: `sqlite` or `json`.
- `PR_REVIEW_SQLITE_PATH`: defaults to `artifacts/pr_reviews.db`.
- `PR_REVIEW_JSON_LOG_PATH`: defaults to `artifacts/pr_reviews.jsonl`.
- `PR_REVIEW_EVALUATION_PATH`: defaults to `evaluation.json`.

## Tests

```powershell
.\.venv\Scripts\python -m pytest -q
```
