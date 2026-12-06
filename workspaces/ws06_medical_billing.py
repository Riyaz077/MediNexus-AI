import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import bar_chart, donut_chart, line_chart
from core.analytics_engine import compute_billing_metrics
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def render() -> None:
    st.markdown("### Medical Billing & Revenue Analytics")
    st.caption("Revenue-cycle management intelligence tracking billed charges, payment collections, aging balances, and collection delays.")

    df_raw, _ = resolve_workspace_dataframe("Medical Billing", ["bill_id", "total_bill", "payment_amount", "outstanding_balance"])
    df = apply_common_filters(df_raw, "ws06")

    if df.empty:
        st.warning("No billing records available.")
        return

    m = compute_billing_metrics(df)
    render_kpi_row([
        {"label": "Total Net Billed", "value": f"${m['total_billed']:,.0f}" if m["total_billed"] is not None else None, "unit": "USD", "status": "neutral", "description": "Net patient/payer bills"},
        {"label": "Total Collected", "value": f"${m['total_collected']:,.0f}" if m["total_collected"] is not None else None, "unit": "USD", "status": "positive", "description": "Settled payments"},
        {"label": "Outstanding Balance", "value": f"${m['outstanding_balance']:,.0f}" if m["outstanding_balance"] is not None else None, "unit": "USD", "status": "warning", "description": "Open receivables"},
        {"label": "Collection Rate", "value": m["collection_rate"], "unit": "%", "status": "positive" if (m["collection_rate"] or 0) >= 85 else "warning", "description": "Collected / Billed"},
        {"label": "Avg Payment Delay", "value": m["avg_payment_delay"], "unit": "days", "status": "warning" if (m["avg_payment_delay"] or 0) > 35 else "positive", "description": "Mean settlement lag"},
    ])

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if "billing_status" in df.columns:
            st_df = df.groupby("billing_status").size().reset_index(name="Invoices")
            st.plotly_chart(donut_chart(st_df, "billing_status", "Invoices", "Invoice Settlement Status Distribution"), width='stretch')
    with c2:
        if "department" in df.columns and "outstanding_balance" in df.columns:
            out_dept = df.groupby("department")["outstanding_balance"].sum().reset_index().sort_values("outstanding_balance", ascending=False)
            st.plotly_chart(bar_chart(out_dept, "department", "outstanding_balance", "Outstanding Receivables by Department ($)"), width='stretch')

    if "bill_date" in df.columns and "payment_amount" in df.columns:
        tmp = df.copy()
        tmp["month"] = pd.to_datetime(tmp["bill_date"], errors="coerce").dt.to_period("M").astype(str)
        b_col = "net_billed_amount" if "net_billed_amount" in tmp.columns else "total_bill"
        m_rev = tmp.groupby("month")[[b_col, "payment_amount"]].sum().reset_index().sort_values("month")
        st.plotly_chart(line_chart(m_rev, "month", [b_col, "payment_amount"], "Monthly Billed vs. Collected Revenue Trend"), width='stretch')
