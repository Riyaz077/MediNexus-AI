import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import bar_chart
from core.analytics_engine import compute_hospital_summary, run_digital_twin_simulation
from workspaces.shared_filters import resolve_workspace_dataframe


def render() -> None:
    st.markdown("### Hospital Digital Twin & Scenario Studio")
    st.caption("Interactive operational scenario simulator modeling bed occupancy, waiting times, staffing loads, and financial margins under user-defined assumptions.")

    df, _ = resolve_workspace_dataframe("Unified Hospital Operations (Master)")
    demo_bundle = st.session_state.get("demo_datasets") if st.session_state.get("data_mode") != "Uploaded Dataset" else None
    summary = compute_hospital_summary(df, demo_bundle)

    base_adm = float(summary.get("total_admissions") or 900) / 6.0
    base_beds = float(demo_bundle["Hospital Departments"]["total_beds"].sum()) if (demo_bundle and "Hospital Departments" in demo_bundle) else 320.0
    base_los = float(summary.get("avg_los") or 4.1)
    base_staff = float(len(demo_bundle["Hospital Employees"])) if (demo_bundle and "Hospital Employees" in demo_bundle) else 180.0
    base_rev = float(summary.get("total_revenue") or 1200000) / 6.0
    base_exp = float(summary.get("total_expenses") or 850000) / 6.0
    base_wait = float(summary.get("avg_waiting_time") or 36.0)

    preset = st.selectbox(
        "Load Scenario Preset",
        ["Custom Parameters", "Seasonal Surge (+25% Admissions)", "Staffing Shortage (-15% Staff)", "Bed Expansion (+40 Beds) & ALOS Reduction", "Cost Optimization (-10% Expense)"],
        key="ws13_preset",
    )

    def_adm, def_bed, def_los, def_staff, def_rev, def_cost = 0.0, 0, 0.0, 0.0, 0.0, 0.0
    if preset == "Seasonal Surge (+25% Admissions)":
        def_adm = 25.0
    elif preset == "Staffing Shortage (-15% Staff)":
        def_staff = -15.0
    elif preset == "Bed Expansion (+40 Beds) & ALOS Reduction":
        def_bed, def_los = 40, -0.4
    elif preset == "Cost Optimization (-10% Expense)":
        def_cost = -10.0

    c1, c2, c3 = st.columns(3)
    with c1:
        adm_pct = st.slider("Admission Volume Change (%)", -40.0, 60.0, def_adm, 2.5, key="ws13_adm")
        bed_adj = st.slider("Bed Capacity Change (Beds)", -60, 100, def_bed, 5, key="ws13_bed")
    with c2:
        los_adj = st.slider("Length of Stay Adjustment (Days)", -1.5, 2.5, def_los, 0.1, key="ws13_los")
        staff_pct = st.slider("Staff Availability Change (%)", -30.0, 40.0, def_staff, 2.5, key="ws13_staff")
    with c3:
        rev_pct = st.slider("Reimbursement / Revenue Rate (%)", -20.0, 30.0, def_rev, 2.0, key="ws13_rev")
        cost_pct = st.slider("Operational Cost Adjustment (%)", -25.0, 30.0, def_cost, 2.0, key="ws13_cost")

    sim = run_digital_twin_simulation(
        baseline_admissions=base_adm,
        baseline_beds=base_beds,
        baseline_los=base_los,
        baseline_staff=base_staff,
        baseline_revenue=base_rev,
        baseline_expense=base_exp,
        baseline_wait=base_wait,
        admit_delta_pct=adm_pct,
        bed_delta=bed_adj,
        los_delta_days=los_adj,
        staff_delta_pct=staff_pct,
        rev_delta_pct=rev_pct,
        cost_delta_pct=cost_pct,
    )

    st.warning(sim["disclaimer"])

    b, s, d = sim["baseline"], sim["simulated"], sim["deltas"]
    render_kpi_row([
        {"label": "Simulated Occupancy", "value": s["occupancy_rate_pct"], "unit": "%", "delta": f"{d['occupancy_diff_pct']:+.1f}%", "status": "warning" if s["occupancy_rate_pct"] > 88 else "positive", "description": f"Baseline: {b['occupancy_rate_pct']}%"},
        {"label": "Simulated Wait Time", "value": s["avg_waiting_mins"], "unit": "min", "delta": f"{d['waiting_time_diff_mins']:+.1f}m", "status": "negative" if d["waiting_time_diff_mins"] > 5 else "positive", "description": f"Baseline: {b['avg_waiting_mins']}m"},
        {"label": "Monthly Revenue", "value": f"${s['monthly_revenue']:,.0f}", "unit": "USD", "delta": f"${d['revenue_diff']:+,.0f}", "status": "positive" if d["revenue_diff"] >= 0 else "negative", "description": "Simulated monthly"},
        {"label": "Monthly Expense", "value": f"${s['monthly_expense']:,.0f}", "unit": "USD", "delta": f"${d['expense_diff']:+,.0f}", "status": "negative" if d["expense_diff"] > 0 else "positive", "description": "Simulated monthly"},
        {"label": "Net Monthly Margin", "value": f"${s['net_margin']:,.0f}", "unit": "USD", "delta": f"${d['net_margin_diff']:+,.0f}", "status": "positive" if s["net_margin"] >= 0 else "negative", "description": "Revenue - Expense"},
    ])

    comp_df = pd.DataFrame([
        {"Metric": "Monthly Revenue ($)", "Scenario": "Baseline", "Value": b["monthly_revenue"]},
        {"Metric": "Monthly Revenue ($)", "Scenario": "Simulated", "Value": s["monthly_revenue"]},
        {"Metric": "Monthly Expense ($)", "Scenario": "Baseline", "Value": b["monthly_expense"]},
        {"Metric": "Monthly Expense ($)", "Scenario": "Simulated", "Value": s["monthly_expense"]},
        {"Metric": "Net Margin ($)", "Scenario": "Baseline", "Value": b["net_margin"]},
        {"Metric": "Net Margin ($)", "Scenario": "Simulated", "Value": s["net_margin"]},
    ])
    st.plotly_chart(bar_chart(comp_df, "Metric", "Value", "Baseline vs. Simulated Monthly Financial Comparison", color="Scenario"), width='stretch')
