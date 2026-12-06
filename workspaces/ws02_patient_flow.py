import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import line_chart, bar_chart, heatmap_chart
from core.analytics_engine import safe_mean
from core.ml_engine import run_time_series_forecast
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def render() -> None:
    st.markdown("### Patient Flow Intelligence")
    st.caption("Analyze admission inflows, discharge velocity, length-of-stay distributions, waiting-time bottlenecks, and short-term volume forecasts.")

    df_raw, _ = resolve_workspace_dataframe("Hospital Admissions", ["admission_date", "waiting_time", "length_of_stay"])
    df = apply_common_filters(df_raw, "ws02")

    if df.empty:
        st.warning("No patient flow records available.")
        return

    avg_los = safe_mean(df["length_of_stay"]) if "length_of_stay" in df.columns else None
    avg_wait = safe_mean(df["waiting_time"]) if "waiting_time" in df.columns else None
    ed_share = round((df["admission_type"].astype(str).str.lower() == "emergency").mean() * 100, 1) if "admission_type" in df.columns else None
    readmit_rate = round(pd.to_numeric(df["readmission_indicator"], errors="coerce").mean() * 100, 1) if "readmission_indicator" in df.columns else None

    render_kpi_row([
        {"label": "Total Flow Episodes", "value": f"{len(df):,}", "unit": "visits", "status": "neutral", "description": "Filtered admissions"},
        {"label": "Mean Length of Stay", "value": round(avg_los, 2) if avg_los is not None else None, "unit": "days", "status": "neutral", "description": "Inpatient duration"},
        {"label": "Mean Waiting Time", "value": round(avg_wait, 1) if avg_wait is not None else None, "unit": "min", "status": "warning" if (avg_wait or 0) > 40 else "positive", "description": "Intake delay"},
        {"label": "Emergency Share", "value": ed_share, "unit": "%", "status": "warning" if (ed_share or 0) > 45 else "neutral", "description": "Unscheduled arrivals"},
        {"label": "Readmission Rate", "value": readmit_rate, "unit": "%", "status": "warning" if (readmit_rate or 0) > 12 else "positive", "description": "30-day return flag"},
    ])

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if "admission_date" in df.columns:
            tmp = df.copy()
            tmp["week"] = pd.to_datetime(tmp["admission_date"], errors="coerce").dt.to_period("W").astype(str)
            inflow = tmp.groupby("week").size().reset_index(name="Admissions").sort_values("week")
            st.plotly_chart(line_chart(inflow, "week", "Admissions", "Weekly Patient Admission Inflow"), width='stretch')
    with c2:
        if "department" in df.columns and "waiting_time" in df.columns:
            w_dept = df.groupby("department")["waiting_time"].mean().reset_index().sort_values("waiting_time", ascending=False)
            w_dept["waiting_time"] = w_dept["waiting_time"].round(1)
            st.plotly_chart(bar_chart(w_dept, "department", "waiting_time", "Average Waiting Time by Department (Minutes)"), width='stretch')

    c3, c4 = st.columns(2)
    with c3:
        if "department" in df.columns and "length_of_stay" in df.columns:
            los_dept = df.groupby("department")["length_of_stay"].mean().reset_index().sort_values("length_of_stay", ascending=False)
            los_dept["length_of_stay"] = los_dept["length_of_stay"].round(2)
            st.plotly_chart(bar_chart(los_dept, "department", "length_of_stay", "Mean Length of Stay by Department (Days)"), width='stretch')
    with c4:
        if "admission_date" in df.columns and "department" in df.columns:
            tmp = df.copy()
            tmp["day_of_week"] = pd.to_datetime(tmp["admission_date"], errors="coerce").dt.day_name()
            piv = tmp.pivot_table(index="department", columns="day_of_week", values="patient_id" if "patient_id" in tmp.columns else tmp.columns[0], aggfunc="count", fill_value=0)
            day_order = [d for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"] if d in piv.columns]
            if day_order:
                piv = piv[day_order]
            st.plotly_chart(heatmap_chart(piv, "Patient Arrival Heatmap (Department vs. Day of Week)"), width='stretch')

    st.markdown("#### Short-Term Admission Volume Forecast (Operational Planning)")
    if "admission_date" in df.columns:
        horizon = st.slider("Forecast Horizon (Days)", 7, 30, 14, key="ws02_horizon")
        fc = run_time_series_forecast(df, "admission_date", freq="D", horizon=horizon)
        if "error" not in fc:
            fut_df = pd.DataFrame({
                "Date": fc["future_dates"],
                "Forecasted_Admissions": fc["future_values"].round(1),
                "Lower_95_CI": fc["ci_lower"].round(1),
                "Upper_95_CI": fc["ci_upper"].round(1),
            })
            st.plotly_chart(line_chart(fut_df, "Date", ["Forecasted_Admissions", "Lower_95_CI", "Upper_95_CI"], f"{horizon}-Day Admission Demand Projection (MAE: {fc['metrics']['MAE']})"), width='stretch')
            st.caption("Disclaimer: Statistical forecast generated from historical arrival timestamps for operational staffing and capacity planning.")
