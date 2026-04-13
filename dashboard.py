"""Streamlit dashboard for review quality trends."""

from __future__ import annotations

from collections import Counter

import pandas as pd
import streamlit as st

from service import PRReviewService
from utils.config import settings
from utils.logging_store import ReviewLogger


st.set_page_config(page_title=settings.app_name, layout="wide")
st.title("PR-Review-Assist-AI")

logger = ReviewLogger(settings.sqlite_path, settings.json_log_path, settings.log_backend)
records = logger.recent(limit=500)

with st.sidebar:
    st.header("Analyze a PR")
    repo_url = st.text_input("Repository URL")
    diff = st.text_area("Unified diff", height=260)
    if st.button("Run analysis"):
        service = PRReviewService(settings)
        result = service.analyze(repo_url=repo_url or None, diff=diff or None)
        st.success("Analysis complete")
        st.json(result)
        records = logger.recent(limit=500)

if not records:
    st.info("No PR reviews logged yet. Run an analysis from the sidebar or API.")
    st.stop()

rows = []
suggestion_counts: Counter[str] = Counter()
for record in records:
    payload = record.get("payload", {})
    rows.append(
        {
            "created_at": record.get("created_at") or payload.get("analyzed_at"),
            "repo": record.get("repo") or payload.get("repo_url") or payload.get("repo_path") or "local",
            "quality_score": record.get("quality_score") or payload.get("quality_score"),
            "issue_count": record.get("issue_count") or len(payload.get("issues_detected", [])),
            "suggestion_count": record.get("suggestion_count") or len(payload.get("suggestions", [])),
        }
    )
    for suggestion in payload.get("suggestions", []):
        suggestion_counts[suggestion.get("suggestion", "unknown")] += 1

df = pd.DataFrame(rows)
df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")

metric_cols = st.columns(4)
metric_cols[0].metric("PRs analyzed", len(df))
metric_cols[1].metric("Avg quality score", f"{df['quality_score'].mean():.2f}")
metric_cols[2].metric("Detected issues", int(df["issue_count"].sum()))
metric_cols[3].metric("Suggestions", int(df["suggestion_count"].sum()))

st.subheader("Quality score trend")
st.line_chart(df.sort_values("created_at").set_index("created_at")["quality_score"])

left, right = st.columns(2)
with left:
    st.subheader("Suggestions breakdown")
    if suggestion_counts:
        st.bar_chart(pd.DataFrame(suggestion_counts.items(), columns=["suggestion", "count"]).set_index("suggestion"))
    else:
        st.caption("No suggestions logged.")

with right:
    st.subheader("Issue trend")
    st.area_chart(df.sort_values("created_at").set_index("created_at")["issue_count"])

st.subheader("Recent reviews")
st.dataframe(df.sort_values("created_at", ascending=False), use_container_width=True)

