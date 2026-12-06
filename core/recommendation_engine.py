import pandas as pd
from core.analytics_engine import (
    compute_hospital_summary,
    compute_billing_metrics,
    compute_claims_metrics,
    safe_mean,
)


def generate_business_recommendations(
    df_active: pd.DataFrame,
    demo_bundle: dict[str, pd.DataFrame] | None = None,
    occ_threshold: float = 85.0,
    wait_threshold: float = 40.0,
    tat_threshold: float = 65.0,
) -> list[dict]:
    recs = []
    summary = compute_hospital_summary(df_active, demo_bundle)

    # 1. Bed Occupancy Threshold Rule
    occ = summary.get("bed_occupancy_rate")
    if occ is not None and occ >= occ_threshold:
        recs.append({
            "priority": "Critical" if occ >= 92.0 else "High",
            "department": "Hospital-Wide / Bed Management",
            "finding": f"Hospital bed occupancy rate stands at {occ:.1f}%, exceeding the {occ_threshold:.1f}% operational planning threshold.",
            "issue": "Elevated bed utilization compresses surge capacity and increases emergency department boarding delays.",
            "kpi_evidence": "Bed Occupancy Rate (%)",
            "observed_metric": f"{occ:.1f}% (Threshold: {occ_threshold:.1f}%)",
            "recommended_action": "Review cross-departmental bed allocation, expedite morning discharge clearances, and activate step-down ward transfers.",
            "expected_impact": "Estimated 4%–7% improvement in effective bed turnover capacity based on historical discharge turnaround distributions.",
            "implementation": "Coordinate daily 9:00 AM multidisciplinary discharge huddles across high-occupancy wards.",
            "assumptions": "Assumes stable admission inflow and availability of post-acute home health / rehab step-down slots.",
        })

    # 2. Patient Waiting Time Rule
    wait = summary.get("avg_waiting_time")
    if wait is not None and wait >= wait_threshold:
        high_wait_dept = "General / Triage"
        if "department" in df_active.columns and "waiting_time" in df_active.columns:
            dept_waits = df_active.groupby("department")["waiting_time"].mean().sort_values(ascending=False)
            if len(dept_waits) > 0:
                high_wait_dept = f"{dept_waits.index[0]} ({dept_waits.iloc[0]:.1f} min)"
        recs.append({
            "priority": "High",
            "department": high_wait_dept,
            "finding": f"Average patient waiting time is {wait:.1f} minutes (target ceiling: {wait_threshold:.1f} min). Highest concentration in {high_wait_dept}.",
            "issue": "Prolonged front-end waiting degrades patient satisfaction and increases left-without-being-seen (LWBS) operational risk.",
            "kpi_evidence": "Average Waiting Time (Minutes)",
            "observed_metric": f"{wait:.1f} min",
            "recommended_action": "Rebalance triage nurse shift coverage during peak arrival windows and decouple fast-track outpatient diagnostics.",
            "expected_impact": "Estimated 12%–18% reduction in median triage wait duration during peak midday blocks.",
            "implementation": "Align shift rosters with hourly admission arrival curves in Workforce Analytics.",
            "assumptions": "Calculated from recorded timestamp deltas; assumes no sudden mass-casualty surge.",
        })

    # 3. Revenue Cycle & Outstanding Billing Rule
    bill_metrics = compute_billing_metrics(df_active)
    coll_rate = bill_metrics.get("collection_rate")
    out_bal = bill_metrics.get("outstanding_balance")
    if coll_rate is not None and coll_rate < 85.0:
        recs.append({
            "priority": "High" if coll_rate < 78.0 else "Medium",
            "department": "Revenue Cycle & Medical Billing",
            "finding": f"Net revenue collection rate is {coll_rate:.1f}% with ${out_bal:,.2f} in outstanding patient/payer balances.",
            "issue": "Delayed collections and uncollected self-pay/partial balances strain working capital liquidity.",
            "kpi_evidence": "Collection Rate (%) & Outstanding Balance ($)",
            "observed_metric": f"{coll_rate:.1f}% collected | ${out_bal:,.2f} outstanding",
            "recommended_action": "Prioritize aging receivables >45 days, automate pre-discharge financial counseling, and audit underpaid invoices.",
            "expected_impact": "Recovering 15% of aged receivables represents an estimated working-capital inflow of $" + f"{(out_bal * 0.15):,.2f}.",
            "implementation": "Segment unpaid accounts by balance tier and payer class in Medical Billing Analytics.",
            "assumptions": "Estimate assumes standard historical recovery elasticity on non-disputed balances.",
        })

    # 4. Insurance Claims Rejection Rule
    df_claims = demo_bundle.get("Insurance Claims") if demo_bundle else (df_active if "claim_status" in df_active.columns else None)
    if df_claims is not None and "claim_status" in df_claims.columns:
        c_metrics = compute_claims_metrics(df_claims)
        rej_rate = c_metrics.get("rejection_rate")
        if rej_rate is not None and rej_rate >= 8.0:
            top_reason = "Coding / Documentation"
            if "rejection_reason" in df_claims.columns:
                reasons = df_claims[df_claims["rejection_reason"] != "None"]["rejection_reason"].value_counts()
                if len(reasons) > 0:
                    top_reason = f"{reasons.index[0]} ({reasons.iloc[0]} claims)"
            recs.append({
                "priority": "High",
                "department": "Insurance & Reimbursement Operations",
                "finding": f"Insurance claim rejection rate reached {rej_rate:.1f}% (${c_metrics.get('rejected_claim_amount', 0):,.2f} denied). Primary driver: {top_reason}.",
                "issue": "Elevated denial rates delay reimbursement cycles and increase administrative rework overhead.",
                "kpi_evidence": "Claim Rejection Rate (%) & Rejected Amount ($)",
                "observed_metric": f"{rej_rate:.1f}% rejection rate",
                "recommended_action": "Deploy pre-submission coding validation rules and mandatory prior-authorization checklists for high-denial payers.",
                "expected_impact": "Reducing preventable coding/pre-auth denials by half could restore ~$" + f"{(c_metrics.get('rejected_claim_amount', 0) * 0.5):,.2f} in claim recoveries.",
                "implementation": "Review flagged claims in Insurance Claims Intelligence with medical coding auditors.",
                "assumptions": "Applies only to avoidable administrative rejections, excluding valid policy exclusions.",
            })

    # 5. Pharmacy Low-Stock & Expiry Rule
    df_pharm = demo_bundle.get("Pharmacy Inventory") if demo_bundle else (df_active if "stock_level" in df_active.columns else None)
    if df_pharm is not None and "stock_level" in df_pharm.columns and "reorder_threshold" in df_pharm.columns:
        low_cnt = int((df_pharm["stock_level"] <= df_pharm["reorder_threshold"]).sum())
        exp_cnt = int((df_pharm["days_to_expiry"] <= 45).sum()) if "days_to_expiry" in df_pharm.columns else 0
        if low_cnt > 0 or exp_cnt > 0:
            recs.append({
                "priority": "Critical" if low_cnt >= 10 else "Medium",
                "department": "Pharmacy & Supply Chain",
                "finding": f"Detected {low_cnt} medicine SKUs at or below reorder threshold and {exp_cnt} batches expiring within 45 days.",
                "issue": "Concurrent stockout exposure on high-turn medications and expiry write-off risk on slow-moving inventory.",
                "kpi_evidence": "Low-Stock SKU Count & Near-Expiry Batch Count",
                "observed_metric": f"{low_cnt} low-stock | {exp_cnt} near-expiry",
                "recommended_action": "Trigger automated replenishment orders for low-stock SKUs and redistribute near-expiry batches to higher-consumption units.",
                "expected_impact": "Mitigates clinical supply disruption and reduces potential inventory expiry wastage.",
                "implementation": "Execute First-Expire-First-Out (FEFO) stock rotation across departmental dispensaries.",
                "assumptions": "Based on current daily consumption rates and supplier lead times; non-clinical logistics action only.",
            })

    # 6. Laboratory Turnaround Time Rule
    df_lab = demo_bundle.get("Laboratory Tests") if demo_bundle else (df_active if "turnaround_time_mins" in df_active.columns else None)
    if df_lab is not None and "turnaround_time_mins" in df_lab.columns:
        avg_tat = safe_mean(df_lab["turnaround_time_mins"])
        if avg_tat is not None and avg_tat >= tat_threshold:
            recs.append({
                "priority": "Medium",
                "department": "Diagnostic Laboratory Operations",
                "finding": f"Mean laboratory turnaround time is {avg_tat:.1f} minutes (planning benchmark: {tat_threshold:.1f} min).",
                "issue": "Diagnostic reporting delays slow inpatient clinical decision-making and emergency discharge disposition.",
                "kpi_evidence": "Average Laboratory Turnaround Time (Minutes)",
                "observed_metric": f"{avg_tat:.1f} min",
                "recommended_action": "Segregate STAT/Urgent specimen processing lanes from routine batch runs during peak morning collection hours.",
                "expected_impact": "Estimated 10–15 minute reduction in STAT panel turnaround times.",
                "implementation": "Audit sample collection-to-accessioning handoff intervals in Laboratory Operations Intelligence.",
                "assumptions": "Operational workflow optimization; does not alter diagnostic assay protocols.",
            })

    if not recs:
        recs.append({
            "priority": "Low",
            "department": "Enterprise Operations",
            "finding": "All monitored operational, financial, and resource thresholds are currently within configured baseline bounds.",
            "issue": "No immediate threshold breaches detected in the active dataset.",
            "kpi_evidence": "Multi-Domain KPI Scorecard",
            "observed_metric": "Within Target Bounds",
            "recommended_action": "Continue routine monitoring and run stress-test scenarios in the Hospital Digital Twin Studio.",
            "expected_impact": "Sustained operational resilience and proactive surge readiness.",
            "implementation": "Review weekly trend variances across departments.",
            "assumptions": "Based on currently loaded dataset fields and configured thresholds.",
        })

    return recs
