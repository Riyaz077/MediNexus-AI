import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import bar_chart, donut_chart, line_chart
from core.analytics_engine import safe_mean
from core.ml_engine import run_time_series_forecast
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def render() -> None:
    st.markdown("### Laboratory Operations Intelligence")
    st.caption("Diagnostic laboratory throughput, turnaround time (TAT) performance, pending test queues, and workload forecasting.")

    df_raw, _ = resolve_workspace_dataframe("Laboratory Tests", ["lab_test_id", "test_type", "turnaround_time_mins"])
    df = apply_common_filters(df_raw, "ws09")

    if df.empty:
        st.warning("No laboratory operations records available.")
        return

    total_tests = len(df)
    comp = int((df["test_status"].astype(str).str.lower() == "completed").sum()) if "test_status" in df.columns else total_tests
    pend = int((df["test_status"].astype(str).str.lower() == "pending").sum()) if "test_status" in df.columns else 0
    comp_rate = round((comp / max(1, total_tests)) * 100, 1)
    avg_tat = safe_mean(df["turnaround_time_mins"]) if "turnaround_time_mins" in df.columns else None

    render_kpi_row([
        {"label": "Total Lab Orders", "value": f"{total_tests:,}", "unit": "tests", "status": "neutral", "description": "Diagnostic orders"},
        {"label": "Completed Tests", "value": f"{comp:,}", "unit": "tests", "status": "positive", "description": f"{comp_rate}% completion rate"},
        {"label": "Pending Queue", "value": f"{pend:,}", "unit": "tests", "status": "warning" if pend > 80 else "neutral", "description": "In-process specimens"},
        {"label": "Mean Turnaround Time", "value": round(avg_tat, 1) if avg_tat is not None else None, "unit": "min", "status": "warning" if (avg_tat or 0) > 65 else "positive", "description": "Collection to result"},
    ])

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if "test_type" in df.columns and "turnaround_time_mins" in df.columns:
            tat_df = df.groupby("test_type")["turnaround_time_mins"].mean().reset_index().sort_values("turnaround_time_mins", ascending=False)
            tat_df["turnaround_time_mins"] = tat_df["turnaround_time_mins"].round(1)
            st.plotly_chart(bar_chart(tat_df, "test_type", "turnaround_time_mins", "Average Turnaround Time by Diagnostic Panel (Min)"), width='stretch')
    with c2:
        if "test_status" in df.columns:
            st_df = df.groupby("test_status").size().reset_index(name="Count")
            st.plotly_chart(donut_chart(st_df, "test_status", "Count", "Laboratory Order Status Breakdown"), width='stretch')

    if "sample_collection_time" in df.columns:
        fc = run_time_series_forecast(df, "sample_collection_time", freq="D", horizon=14)
        if "error" not in fc:
            fut = pd.DataFrame({"Date": fc["future_dates"], "Projected_Daily_Tests": fc["future_values"].round(1)})
            st.plotly_chart(line_chart(fut, "Date", "Projected_Daily_Tests", "14-Day Laboratory Specimen Volume Forecast"), width='stretch')
