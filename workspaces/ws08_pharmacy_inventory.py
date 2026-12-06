import numpy as np
import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import bar_chart
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def render() -> None:
    st.markdown("### Pharmacy & Inventory Intelligence")
    st.caption("Monitor medication SKU stock levels, replenishment thresholds, expiry risk prioritization, and inventory valuation.")

    df_raw, _ = resolve_workspace_dataframe("Pharmacy Inventory", ["medicine_name", "stock_level", "days_to_expiry"])
    df = apply_common_filters(df_raw, "ws08")

    if df.empty or "stock_level" not in df.columns:
        st.info("Pharmacy fields ('medicine_name', 'stock_level', 'reorder_threshold') required.")
        return

    total_skus = len(df)
    total_units = int(df["stock_level"].sum())
    low_stock = int((df["stock_level"] <= df["reorder_threshold"]).sum()) if "reorder_threshold" in df.columns else 0
    exp_risk = int((df["days_to_expiry"] <= 45).sum()) if "days_to_expiry" in df.columns else 0
    inv_val = float(df["inventory_value"].sum()) if "inventory_value" in df.columns else 0.0

    render_kpi_row([
        {"label": "Active Medicine SKUs", "value": f"{total_skus:,}", "unit": "items", "status": "neutral", "description": "Tracked formulations"},
        {"label": "Total Stock Quantity", "value": f"{total_units:,}", "unit": "units", "status": "neutral", "description": "On-hand dispensary units"},
        {"label": "Low-Stock Alerts", "value": low_stock, "unit": "SKUs", "status": "negative" if low_stock > 0 else "positive", "description": "At/below reorder point"},
        {"label": "Expiry Risk (<=45d)", "value": exp_risk, "unit": "batches", "status": "warning" if exp_risk > 0 else "positive", "description": "FEFO rotation priority"},
        {"label": "Inventory Valuation", "value": f"${inv_val:,.0f}", "unit": "USD", "status": "positive", "description": "Current stock value"},
    ])

    st.markdown("---")
    if "daily_consumption" in df.columns and "lead_time_days" in df.columns:
        work = df.copy()
        work["Days_of_Cover"] = np.round(work["stock_level"] / np.maximum(0.1, work["daily_consumption"]), 1)
        work["Suggested_Reorder_Qty"] = np.maximum(
            0,
            np.ceil((work["daily_consumption"] * (work["lead_time_days"] + 14)) - work["stock_level"])
        ).astype(int)
        c1, c2 = st.columns(2)
        with c1:
            cat_val = work.groupby("drug_category")["inventory_value"].sum().reset_index()
            st.plotly_chart(bar_chart(cat_val, "drug_category", "inventory_value", "Inventory Valuation by Therapeutic Category ($)"), width='stretch')
        with c2:
            top_risk = work.sort_values("Days_of_Cover").head(12)
            st.plotly_chart(bar_chart(top_risk, "medicine_name", "Days_of_Cover", "Lowest Days-of-Stock Coverage (Top 12 SKUs)"), width='stretch')

        st.markdown("#### Automated Logistics Replenishment & Expiry Watchlist")
        st.dataframe(
            work[["medicine_id", "medicine_name", "department", "stock_level", "reorder_threshold", "Days_of_Cover", "Suggested_Reorder_Qty", "days_to_expiry"]].sort_values("Days_of_Cover"),
            width='stretch',
            hide_index=True,
        )
