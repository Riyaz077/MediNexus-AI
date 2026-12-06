import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import line_chart, bar_chart, donut_chart
from core.analytics_engine import compute_hospital_summary
from core.recommendation_engine import generate_business_recommendations
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def render() -> None:
    st.markdown("### Hospital Command Center")
    st.caption("Executive enterprise overview integrating patient flow, bed utilization, financial performance, and operational decision intelligence.")

    df_raw, source_label = resolve_workspace_dataframe("Unified Hospital Operations (Master)")
    demo_bundle = st.session_state.get("demo_datasets") if st.session_state.get("data_mode") != "Uploaded Dataset" else None
    df = apply_common_filters(df_raw, "ws01")

    if df.empty:
        st.warning("No records available for the selected filter criteria.")
        return

    summary = compute_hospital_summary(df, demo_bundle)

    # Row 1 KPIs (5 cards)
    render_kpi_row([
        {"label": "Total Patients", "value": f"{summary['total_patients']:,}", "unit": "unique", "status": "neutral", "description": "Active patient cohort"},
        {"label": "Total Admissions", "value": f"{summary['total_admissions']:,}", "unit": "cases", "status": "positive", "description": "Recorded inpatient/ED"},
        {"label": "Total Discharges", "value": f"{summary['total_discharges']:,}" if summary["total_discharges"] is not None else None, "unit": "completed", "status": "positive", "description": "Cleared episodes"},
        {"label": "Avg Length of Stay", "value": summary["avg_los"], "unit": "days", "status": "neutral", "description": "Mean inpatient stay"},
        {"label": "Bed Occupancy Rate", "value": summary["bed_occupancy_rate"], "unit": "%", "status": "warning" if (summary["bed_occupancy_rate"] or 0) > 85 else "positive", "description": "Current census ratio"},
    ])
    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

    # Row 2 KPIs (5 cards)
    rev = summary["total_revenue"]
    exp = summary["total_expenses"]
    net = summary["net_operating_result"]
    render_kpi_row([
        {"label": "Hospital Revenue", "value": f"${rev:,.0f}" if rev is not None else None, "unit": "USD", "status": "positive", "description": "Collected / recognized"},
        {"label": "Operational Expenses", "value": f"${exp:,.0f}" if exp is not None else None, "unit": "USD", "status": "neutral", "description": "Direct & overhead cost"},
        {"label": "Net Operating Result", "value": f"${net:,.0f}" if net is not None else None, "unit": "USD", "status": "positive" if (net or 0) >= 0 else "negative", "description": "Revenue minus expense"},
        {"label": "Avg Waiting Time", "value": summary["avg_waiting_time"], "unit": "min", "status": "warning" if (summary["avg_waiting_time"] or 0) > 40 else "positive", "description": "Triage to clinical intake"},
        {"label": "Patient Satisfaction", "value": summary["patient_satisfaction"], "unit": "/ 5.0", "status": "positive" if (summary["patient_satisfaction"] or 0) >= 4.0 else "warning", "description": "Post-visit CSAT mean"},
    ])

    st.markdown("---")
    tab_overview, tab_recs, tab_scorecard = st.tabs([
        "Executive Visual Analytics",
        "Automated Business Recommendation Engine",
        "Departmental Performance Scorecard",
    ])

    with tab_overview:
        c1, c2 = st.columns(2)
        with c1:
            if "admission_date" in df.columns:
                tmp = df.copy()
                tmp["month"] = pd.to_datetime(tmp["admission_date"], errors="coerce").dt.to_period("M").astype(str)
                trend = tmp.groupby("month").size().reset_index(name="Admissions").sort_values("month")
                st.plotly_chart(line_chart(trend, "month", "Admissions", "Monthly Hospital Admission Volume"), width='stretch')
            else:
                st.info("Map 'admission_date' to display admission volume trends.")

        with c2:
            if "department" in df.columns:
                dept_cnt = df.groupby("department").size().reset_index(name="Cases").sort_values("Cases", ascending=False)
                st.plotly_chart(bar_chart(dept_cnt, "department", "Cases", "Case Distribution by Clinical Department"), width='stretch')

        c3, c4 = st.columns(2)
        with c3:
            if "admission_type" in df.columns:
                atype = df.groupby("admission_type").size().reset_index(name="Count")
                st.plotly_chart(donut_chart(atype, "admission_type", "Count", "Admission Acuity & Entry Mix"), width='stretch')
        with c4:
            if demo_bundle and "Bed Occupancy" in demo_bundle:
                occ_df = demo_bundle["Bed Occupancy"]
                daily_occ = occ_df.groupby("date")["occupancy_rate_pct"].mean().reset_index()
                st.plotly_chart(line_chart(daily_occ, "date", "occupancy_rate_pct", "60-Day Enterprise Bed Occupancy Trend (%)"), width='stretch')

    with tab_recs:
        occ_thr = float(st.session_state.get("cfg_occ_threshold", 85.0))
        wait_thr = float(st.session_state.get("cfg_wait_threshold", 40.0))
        recs = generate_business_recommendations(df, demo_bundle, occ_threshold=occ_thr, wait_threshold=wait_thr)

        pri_filter = st.multiselect("Filter Priority", ["Critical", "High", "Medium", "Low"], default=["Critical", "High", "Medium", "Low"], key="ws01_rec_pri")
        filtered_recs = [r for r in recs if r["priority"] in pri_filter]

        for r in filtered_recs:
            cls = f"mn-rec-{r['priority'].lower()}"
            st.markdown(
                f"""
                <div class="mn-rec-card {cls}">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                        <strong style="color:#F1F5F9; font-size:0.95rem;">[{r['priority'].upper()}] {r['department']}</strong>
                        <span class="mn-badge-neu">{r['kpi_evidence']}: {r['observed_metric']}</span>
                    </div>
                    <div style="color:#CBD5E1; font-size:0.86rem; margin-bottom:4px;"><strong>Finding:</strong> {r['finding']}</div>
                    <div style="color:#94A3B8; font-size:0.83rem; margin-bottom:4px;"><strong>Operational Issue:</strong> {r['issue']}</div>
                    <div style="color:#38BDF8; font-size:0.85rem; margin-bottom:4px;"><strong>Recommended Action:</strong> {r['recommended_action']}</div>
                    <div style="color:#22C55E; font-size:0.82rem; margin-bottom:4px;"><strong>Expected Impact:</strong> {r['expected_impact']}</div>
                    <div style="color:#64748B; font-size:0.78rem;"><strong>Implementation & Assumptions:</strong> {r['implementation']} | {r['assumptions']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        rec_df = pd.DataFrame(filtered_recs)
        st.download_button(
            "Download Executive Recommendations Report (CSV)",
            data=rec_df.to_csv(index=False).encode("utf-8"),
            file_name="medinexus_executive_recommendations.csv",
            mime="text/csv",
        )

    with tab_scorecard:
        if "department" in df.columns:
            agg_dict = {"patient_id": "count"}
            if "length_of_stay" in df.columns:
                agg_dict["length_of_stay"] = "mean"
            if "waiting_time" in df.columns:
                agg_dict["waiting_time"] = "mean"
            if "payment_amount" in df.columns:
                agg_dict["payment_amount"] = "sum"
            if "treatment_cost" in df.columns:
                agg_dict["treatment_cost"] = "sum"
            scorecard = df.groupby("department").agg(agg_dict).reset_index()
            scorecard = scorecard.rename(columns={
                "patient_id": "Total Cases",
                "length_of_stay": "Avg LOS (Days)",
                "waiting_time": "Avg Wait (Min)",
                "payment_amount": "Collected Revenue ($)",
                "treatment_cost": "Treatment Cost ($)",
            }).round(2)
            st.dataframe(scorecard, width='stretch', hide_index=True)
        else:
            st.info("Department column not detected in active dataset.")
