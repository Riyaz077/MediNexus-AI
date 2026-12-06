from collections import Counter
import re
import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import bar_chart, donut_chart
from core.analytics_engine import safe_mean
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def classify_sentiment(score: float, text: str) -> str:
    txt = str(text).lower()
    if score >= 4 and not any(w in txt for w in ["excessive", "poor"]):
        return "Positive"
    if score <= 2 or any(w in txt for w in ["excessive", "poor", "long waiting"]):
        return "Negative"
    return "Neutral"


def render() -> None:
    st.markdown("### Patient Experience Intelligence")
    st.caption("Evaluate patient satisfaction ratings, service quality dimensions, transparent sentiment classification, and anonymized complaint themes.")

    df_raw, _ = resolve_workspace_dataframe("Patient Feedback", ["satisfaction_score", "feedback_text"])
    df = apply_common_filters(df_raw, "ws11")

    if df.empty:
        st.warning("No patient feedback records available.")
        return

    avg_sat = safe_mean(df["satisfaction_score"]) if "satisfaction_score" in df.columns else None
    avg_wait_r = safe_mean(df["wait_time_rating"]) if "wait_time_rating" in df.columns else None
    avg_qual_r = safe_mean(df["service_quality_rating"]) if "service_quality_rating" in df.columns else None

    if "feedback_text" in df.columns and "satisfaction_score" in df.columns:
        df["Sentiment"] = [classify_sentiment(s, t) for s, t in zip(df["satisfaction_score"], df["feedback_text"])]
        neg_rate = round((df["Sentiment"] == "Negative").mean() * 100, 1)
    else:
        neg_rate = None

    render_kpi_row([
        {"label": "Overall CSAT Score", "value": round(avg_sat, 2) if avg_sat is not None else None, "unit": "/ 5.0", "status": "positive" if (avg_sat or 0) >= 4.0 else "warning", "description": f"{len(df):,} responses"},
        {"label": "Wait-Time Rating", "value": round(avg_wait_r, 2) if avg_wait_r is not None else None, "unit": "/ 5.0", "status": "neutral", "description": "Intake perception"},
        {"label": "Service Quality Rating", "value": round(avg_qual_r, 2) if avg_qual_r is not None else None, "unit": "/ 5.0", "status": "positive", "description": "Care team communication"},
        {"label": "Negative Feedback Share", "value": neg_rate, "unit": "%", "status": "warning" if (neg_rate or 0) > 15 else "positive", "description": "Lexicon + rating model"},
    ])

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if "department" in df.columns and "satisfaction_score" in df.columns:
            d_sat = df.groupby("department")["satisfaction_score"].mean().reset_index().sort_values("satisfaction_score", ascending=False)
            d_sat["satisfaction_score"] = d_sat["satisfaction_score"].round(2)
            st.plotly_chart(bar_chart(d_sat, "department", "satisfaction_score", "Mean Patient Satisfaction by Department"), width='stretch')
    with c2:
        if "Sentiment" in df.columns:
            s_cnt = df.groupby("Sentiment").size().reset_index(name="Responses")
            st.plotly_chart(donut_chart(s_cnt, "Sentiment", "Responses", "Transparent Rule-Based Sentiment Breakdown"), width='stretch')

    if "feedback_text" in df.columns:
        stopwords = {"the", "and", "were", "was", "for", "with", "that", "very", "though", "than", "over", "before", "regarding"}
        words = []
        for txt in df["feedback_text"].dropna().astype(str):
            tokens = re.findall(r"[a-zA-Z]{4,}", txt.lower())
            words.extend([w for w in tokens if w not in stopwords])
        top_w = pd.DataFrame(Counter(words).most_common(12), columns=["Keyword", "Frequency"])
        st.plotly_chart(bar_chart(top_w, "Keyword", "Frequency", "Top Patient Feedback Keywords (Anonymized Corpus)"), width='stretch')
