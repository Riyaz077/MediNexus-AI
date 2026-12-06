import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import line_chart, bar_chart
from core.analytics_engine import safe_sum, safe_mean
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def render() -> None:
    st.markdown("### Healthcare Financial Intelligence")
    st.caption("Analyze hospital revenue, direct treatment costs, departmental budgets, actual expenses, and operating margins.")

    df_raw, _ = resolve_workspace_dataframe("Unified Hospital Operations (Master)")
    demo_bundle = st.session_state.get("demo_datasets") if st.session_state.get("data_mode") != "Uploaded Dataset" else None
    df = apply_common_filters(df_raw, "ws05")

    rev = safe_sum(df["payment_amount"]) if "payment_amount" in df.columns else None
    billed = safe_sum(df["net_billed_amount"]) if "net_billed_amount" in df.columns else (safe_sum(df["total_bill"]) if "total_bill" in df.columns else None)
    cost = safe_sum(df["treatment_cost"]) if "treatment_cost" in df.columns else None
    n_patients = max(1, int(df["patient_id"].nunique())) if "patient_id" in df.columns else max(1, len(df))

    cost_per_pat = round(cost / n_patients, 2) if cost is not None else None
    rev_per_adm = round(rev / max(1, len(df)), 2) if rev is not None else None
    margin_pct = round(((rev - cost) / rev) * 100, 1) if (rev and cost is not None and rev > 0) else None

    render_kpi_row([
        {"label": "Recognized Revenue", "value": f"${rev:,.0f}" if rev is not None else None, "unit": "USD", "status": "positive", "description": "Collected payments"},
        {"label": "Net Billed Charges", "value": f"${billed:,.0f}" if billed is not None else None, "unit": "USD", "status": "neutral", "description": "Invoiced post-discount"},
        {"label": "Direct Treatment Cost", "value": f"${cost:,.0f}" if cost is not None else None, "unit": "USD", "status": "neutral", "description": "Clinical delivery cost"},
        {"label": "Cost Per Patient", "value": f"${cost_per_pat:,.0f}" if cost_per_pat is not None else None, "unit": "USD", "status": "neutral", "description": "Average unit cost"},
        {"label": "Operating Margin", "value": margin_pct, "unit": "%", "status": "positive" if (margin_pct or 0) >= 15 else "warning", "description": "Collected vs. direct cost"},
    ])

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if "department" in df.columns and "payment_amount" in df.columns and "treatment_cost" in df.columns:
            fin_dept = df.groupby("department")[["payment_amount", "treatment_cost"]].sum().reset_index()
            melted = fin_dept.melt(id_vars="department", var_name="Metric", value_name="USD")
            st.plotly_chart(bar_chart(melted, "department", "USD", "Departmental Revenue vs. Direct Treatment Cost", color="Metric"), width='stretch')
    with c2:
        if demo_bundle and "Hospital Expenses" in demo_bundle:
            exp_df = demo_bundle["Hospital Expenses"]
            bva = exp_df.groupby("department")[["budgeted_expense", "total_expense"]].sum().reset_index()
            bva_m = bva.melt(id_vars="department", var_name="Category", value_name="USD")
            st.plotly_chart(bar_chart(bva_m, "department", "USD", "Departmental Budget vs. Actual Expense (6-Month)", color="Category"), width='stretch')

    if demo_bundle and "Hospital Expenses" in demo_bundle:
        exp_df = demo_bundle["Hospital Expenses"].copy()
        exp_df["month_str"] = pd.to_datetime(exp_df["month"]).dt.strftime("%Y-%m")
        m_trend = exp_df.groupby("month_str")[["payroll_expense", "clinical_supplies_expense", "facility_ops_expense"]].sum().reset_index()
        m_melt = m_trend.melt(id_vars="month_str", var_name="Cost_Driver", value_name="USD")
        st.plotly_chart(line_chart(m_melt, "month_str", "USD", "Monthly Operating Expense Structure by Cost Driver", color="Cost_Driver"), width='stretch')
