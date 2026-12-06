import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import bar_chart, line_chart, donut_chart
from core.analytics_engine import safe_mean
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def render() -> None:
    st.markdown("### Clinical Operations Analytics")
    st.caption("Operational service delivery metrics across clinical departments, encounter workloads, diagnosis categories, and procedure volumes.")

    df_raw, _ = resolve_workspace_dataframe("Clinical Encounters", ["encounter_id", "diagnosis_category", "procedure_type"])
    df = apply_common_filters(df_raw, "ws04")

    if df.empty:
        st.warning("No clinical operational records available.")
        return

    avg_dur = safe_mean(df["encounter_duration_mins"]) if "encounter_duration_mins" in df.columns else None
    unique_dx = int(df["diagnosis_category"].nunique()) if "diagnosis_category" in df.columns else None
    unique_proc = int(df["procedure_type"].nunique()) if "procedure_type" in df.columns else None

    render_kpi_row([
        {"label": "Clinical Encounters", "value": f"{len(df):,}", "unit": "sessions", "status": "neutral", "description": "Recorded encounters"},
        {"label": "Mean Encounter Time", "value": round(avg_dur, 1) if avg_dur is not None else None, "unit": "min", "status": "neutral", "description": "Service duration"},
        {"label": "Diagnosis Categories", "value": unique_dx, "unit": "groups", "status": "neutral", "description": "ICD service clusters"},
        {"label": "Procedure Types", "value": unique_proc, "unit": "types", "status": "neutral", "description": "Active clinical services"},
    ])

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if "diagnosis_category" in df.columns:
            dx_df = df.groupby("diagnosis_category").size().reset_index(name="Encounters").sort_values("Encounters", ascending=False)
            st.plotly_chart(bar_chart(dx_df, "diagnosis_category", "Encounters", "Encounter Volume by Diagnosis Category"), width='stretch')
    with c2:
        if "procedure_type" in df.columns:
            pr_df = df.groupby("procedure_type").size().reset_index(name="Volume").sort_values("Volume", ascending=False)
            st.plotly_chart(donut_chart(pr_df, "procedure_type", "Volume", "Clinical Procedure Service Mix"), width='stretch')

    if "encounter_date" in df.columns and "department" in df.columns:
        tmp = df.copy()
        tmp["week"] = pd.to_datetime(tmp["encounter_date"], errors="coerce").dt.to_period("W").astype(str)
        wk = tmp.groupby(["week", "department"]).size().reset_index(name="Encounters")
        st.plotly_chart(line_chart(wk, "week", "Encounters", "Weekly Clinical Workload by Department", color="department"), width='stretch')

    st.caption("Governance Note: Clinical Operations Analytics tracks service throughput and departmental utilization. It does not perform medical diagnosis or recommend clinical treatments.")
