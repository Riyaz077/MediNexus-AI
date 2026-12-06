import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import bar_chart, donut_chart
from core.analytics_engine import compute_claims_metrics
from core.ml_engine import run_tabular_ml
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def render() -> None:
    st.markdown("### Insurance Claims Intelligence")
    st.caption("Evaluate payer reimbursement ratios, claim approval/rejection rates, settlement turnaround, and statistical anomaly detection for human audit.")

    df_raw, _ = resolve_workspace_dataframe("Insurance Claims", ["claim_id", "claim_amount", "claim_status"])
    df = apply_common_filters(df_raw, "ws07")

    if df.empty:
        st.warning("No insurance claim records available.")
        return

    cm = compute_claims_metrics(df)
    render_kpi_row([
        {"label": "Total Claims", "value": f"{cm['total_claims']:,}", "unit": "claims", "status": "neutral", "description": "Submitted to payers"},
        {"label": "Approval Rate", "value": cm["approval_rate"], "unit": "%", "status": "positive" if (cm["approval_rate"] or 0) >= 75 else "warning", "description": "Approved & partial"},
        {"label": "Rejection Rate", "value": cm["rejection_rate"], "unit": "%", "status": "negative" if (cm["rejection_rate"] or 0) >= 10 else "positive", "description": "Denied claims"},
        {"label": "Approved Reimbursement", "value": f"${cm['approved_reimbursement']:,.0f}" if cm["approved_reimbursement"] is not None else None, "unit": "USD", "status": "positive", "description": f"Ratio: {cm['reimbursement_ratio']}%"},
        {"label": "Avg Settlement Time", "value": cm["avg_settlement_days"], "unit": "days", "status": "neutral", "description": "Submission to payout"},
    ])

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if "provider_id" in df.columns and "claim_amount" in df.columns:
            prov = df.groupby("provider_id")[["claim_amount", "approved_amount"]].sum().reset_index()
            prov_m = prov.melt(id_vars="provider_id", var_name="Type", value_name="USD")
            st.plotly_chart(bar_chart(prov_m, "provider_id", "USD", "Claimed vs. Approved Reimbursement by Insurance Provider", color="Type"), width='stretch')
    with c2:
        if "rejection_reason" in df.columns:
            rej = df[df["rejection_reason"].astype(str) != "None"]
            if not rej.empty:
                rc = rej.groupby("rejection_reason").size().reset_index(name="Count")
                st.plotly_chart(donut_chart(rc, "rejection_reason", "Count", "Claim Rejection & Partial-Approval Drivers"), width='stretch')

    st.markdown("#### Statistical & ML Claim Anomaly Screening (For Human Audit Review)")
    num_cols = [c for c in ["claim_amount", "approved_amount", "settlement_days"] if c in df.columns]
    if len(num_cols) >= 2 and len(df) >= 20:
        anom = run_tabular_ml(df, "Anomaly Detection", "Isolation Forest", feature_cols=num_cols, contamination=0.04)
        if "error" not in anom:
            res_df = anom["result_df"]
            flagged = df.loc[res_df[res_df["Anomaly_Flag"] == "Flagged for Review"].index].copy()
            flagged["Anomaly_Score"] = res_df.loc[flagged.index, "Anomaly_Score"]
            st.write(f"Isolation Forest screened **{anom['total_evaluated']}** claims and flagged **{anom['flagged_count']}** statistical outliers for billing audit review.")
            st.dataframe(flagged, width='stretch', hide_index=True)
            st.caption("Governance Note: Flagged items represent statistical deviations in claim amount or settlement duration and require human audit verification.")
