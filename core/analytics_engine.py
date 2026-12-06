import numpy as np
import pandas as pd


def safe_mean(series: pd.Series) -> float | None:
    s = pd.to_numeric(series, errors="coerce").dropna()
    return float(s.mean()) if len(s) > 0 else None


def safe_sum(series: pd.Series) -> float | None:
    s = pd.to_numeric(series, errors="coerce").dropna()
    return float(s.sum()) if len(s) > 0 else None


def compute_hospital_summary(df_active: pd.DataFrame, demo_bundle: dict[str, pd.DataFrame] | None = None) -> dict:
    # Pull supplementary tables if running on demo dataset bundle
    df_occ = demo_bundle.get("Bed Occupancy") if demo_bundle else None
    df_exp = demo_bundle.get("Hospital Expenses") if demo_bundle else None
    df_fb = demo_bundle.get("Patient Feedback") if demo_bundle else None

    total_patients = int(df_active["patient_id"].nunique()) if "patient_id" in df_active.columns else len(df_active)
    total_admissions = int(df_active["admission_id"].nunique()) if "admission_id" in df_active.columns else len(df_active)

    if "patient_status" in df_active.columns:
        total_discharges = int((df_active["patient_status"].astype(str).str.lower() == "discharged").sum())
    elif "discharge_date" in df_active.columns:
        total_discharges = int(df_active["discharge_date"].notna().sum())
    else:
        total_discharges = None

    avg_los = safe_mean(df_active["length_of_stay"]) if "length_of_stay" in df_active.columns else None
    avg_wait = safe_mean(df_active["waiting_time"]) if "waiting_time" in df_active.columns else None

    # Bed occupancy
    if "occupancy_rate_pct" in df_active.columns:
        bed_occ = safe_mean(df_active["occupancy_rate_pct"])
    elif df_occ is not None and "occupancy_rate_pct" in df_occ.columns:
        latest_date = df_occ["date"].max()
        bed_occ = safe_mean(df_occ[df_occ["date"] == latest_date]["occupancy_rate_pct"])
    else:
        bed_occ = None

    # Financials
    if "payment_amount" in df_active.columns:
        total_revenue = safe_sum(df_active["payment_amount"])
    elif "net_billed_amount" in df_active.columns:
        total_revenue = safe_sum(df_active["net_billed_amount"])
    elif "total_bill" in df_active.columns:
        total_revenue = safe_sum(df_active["total_bill"])
    else:
        total_revenue = None

    if "treatment_cost" in df_active.columns:
        total_expenses = safe_sum(df_active["treatment_cost"])
    elif df_exp is not None and "total_expense" in df_exp.columns:
        total_expenses = safe_sum(df_exp["total_expense"])
    else:
        total_expenses = None

    net_result = (total_revenue - total_expenses) if (total_revenue is not None and total_expenses is not None) else None

    if "satisfaction_score" in df_active.columns:
        sat_score = safe_mean(df_active["satisfaction_score"])
    elif df_fb is not None and "satisfaction_score" in df_fb.columns:
        sat_score = safe_mean(df_fb["satisfaction_score"])
    else:
        sat_score = None

    return {
        "total_patients": total_patients,
        "total_admissions": total_admissions,
        "total_discharges": total_discharges,
        "avg_los": round(avg_los, 2) if avg_los is not None else None,
        "bed_occupancy_rate": round(bed_occ, 1) if bed_occ is not None else None,
        "total_revenue": round(total_revenue, 2) if total_revenue is not None else None,
        "total_expenses": round(total_expenses, 2) if total_expenses is not None else None,
        "net_operating_result": round(net_result, 2) if net_result is not None else None,
        "avg_waiting_time": round(avg_wait, 1) if avg_wait is not None else None,
        "patient_satisfaction": round(sat_score, 2) if sat_score is not None else None,
    }


def compute_billing_metrics(df: pd.DataFrame) -> dict:
    billed_col = "net_billed_amount" if "net_billed_amount" in df.columns else ("total_bill" if "total_bill" in df.columns else None)
    paid_col = "payment_amount" if "payment_amount" in df.columns else None
    out_col = "outstanding_balance" if "outstanding_balance" in df.columns else None

    total_billed = safe_sum(df[billed_col]) if billed_col else None
    total_collected = safe_sum(df[paid_col]) if paid_col else None
    total_outstanding = safe_sum(df[out_col]) if out_col else (
        max(0.0, total_billed - total_collected) if (total_billed is not None and total_collected is not None) else None
    )
    collection_rate = round((total_collected / total_billed) * 100, 1) if (total_billed and total_collected is not None and total_billed > 0) else None
    avg_bill = safe_mean(df[billed_col]) if billed_col else None
    avg_delay = safe_mean(df["payment_delay_days"]) if "payment_delay_days" in df.columns else None

    unpaid_pct = None
    if "billing_status" in df.columns:
        unpaid_pct = round((df["billing_status"].astype(str).str.lower() == "unpaid").mean() * 100, 1)

    return {
        "total_billed": round(total_billed, 2) if total_billed is not None else None,
        "total_collected": round(total_collected, 2) if total_collected is not None else None,
        "outstanding_balance": round(total_outstanding, 2) if total_outstanding is not None else None,
        "collection_rate": collection_rate,
        "avg_bill_value": round(avg_bill, 2) if avg_bill is not None else None,
        "avg_payment_delay": round(avg_delay, 1) if avg_delay is not None else None,
        "unpaid_invoice_pct": unpaid_pct,
    }


def compute_claims_metrics(df: pd.DataFrame) -> dict:
    total_claims = len(df)
    if total_claims == 0:
        return {}
    status_s = df["claim_status"].astype(str).str.lower() if "claim_status" in df.columns else pd.Series(dtype=str)
    approved_cnt = int(status_s.str.contains("approved").sum()) if len(status_s) else None
    rejected_cnt = int(status_s.str.contains("rejected").sum()) if len(status_s) else None
    pending_cnt = int(status_s.str.contains("pending").sum()) if len(status_s) else None

    total_claimed = safe_sum(df["claim_amount"]) if "claim_amount" in df.columns else None
    total_approved = safe_sum(df["approved_amount"]) if "approved_amount" in df.columns else None
    total_rejected = safe_sum(df["rejected_amount"]) if "rejected_amount" in df.columns else None
    avg_settle = safe_mean(df["settlement_days"]) if "settlement_days" in df.columns else None

    approval_rate = round((approved_cnt / total_claims) * 100, 1) if approved_cnt is not None else None
    rejection_rate = round((rejected_cnt / total_claims) * 100, 1) if rejected_cnt is not None else None
    reimb_ratio = round((total_approved / total_claimed) * 100, 1) if (total_claimed and total_approved is not None and total_claimed > 0) else None

    return {
        "total_claims": total_claims,
        "approved_claims": approved_cnt,
        "rejected_claims": rejected_cnt,
        "pending_claims": pending_cnt,
        "approval_rate": approval_rate,
        "rejection_rate": rejection_rate,
        "total_claim_amount": round(total_claimed, 2) if total_claimed is not None else None,
        "approved_reimbursement": round(total_approved, 2) if total_approved is not None else None,
        "rejected_claim_amount": round(total_rejected, 2) if total_rejected is not None else None,
        "reimbursement_ratio": reimb_ratio,
        "avg_settlement_days": round(avg_settle, 1) if avg_settle is not None else None,
    }


def run_digital_twin_simulation(
    baseline_admissions: float,
    baseline_beds: float,
    baseline_los: float,
    baseline_staff: float,
    baseline_revenue: float,
    baseline_expense: float,
    baseline_wait: float,
    admit_delta_pct: float = 0.0,
    bed_delta: int = 0,
    los_delta_days: float = 0.0,
    staff_delta_pct: float = 0.0,
    rev_delta_pct: float = 0.0,
    cost_delta_pct: float = 0.0,
) -> dict:
    sim_admissions = max(1.0, baseline_admissions * (1.0 + admit_delta_pct / 100.0))
    sim_beds = max(10.0, baseline_beds + bed_delta)
    sim_los = max(0.5, baseline_los + los_delta_days)
    sim_staff = max(5.0, baseline_staff * (1.0 + staff_delta_pct / 100.0))

    # Little's Law inspired daily census estimation: Avg Occupied Beds = Daily Admissions * Avg LOS
    base_daily_admits = baseline_admissions / 30.0
    sim_daily_admits = sim_admissions / 30.0

    base_occupied = min(baseline_beds * 1.15, base_daily_admits * baseline_los)
    sim_occupied = min(sim_beds * 1.25, sim_daily_admits * sim_los)

    base_occ_pct = round((base_occupied / baseline_beds) * 100.0, 1)
    sim_occ_pct = round((sim_occupied / sim_beds) * 100.0, 1)

    # Waiting time scales nonlinearly with occupancy pressure & inverse staff ratio
    occ_pressure_ratio = max(0.5, (sim_occ_pct / max(1.0, base_occ_pct)) ** 1.6)
    staff_relief_ratio = max(0.6, baseline_staff / sim_staff)
    sim_wait = round(baseline_wait * occ_pressure_ratio * staff_relief_ratio, 1)

    # Financial impact
    volume_scale = sim_admissions / max(1.0, baseline_admissions)
    los_cost_scale = sim_los / max(0.5, baseline_los)
    sim_revenue = round(baseline_revenue * volume_scale * (1.0 + rev_delta_pct / 100.0), 2)
    sim_expense = round(
        baseline_expense * (0.55 * volume_scale * los_cost_scale + 0.45 * (sim_staff / max(1.0, baseline_staff)))
        * (1.0 + cost_delta_pct / 100.0),
        2,
    )

    return {
        "disclaimer": "HYPOTHETICAL SIMULATION OUTPUT — Calculated using Little's Law census modeling and operational elasticity assumptions.",
        "baseline": {
            "monthly_admissions": round(baseline_admissions, 1),
            "total_beds": int(baseline_beds),
            "avg_los_days": round(baseline_los, 2),
            "occupancy_rate_pct": base_occ_pct,
            "avg_waiting_mins": round(baseline_wait, 1),
            "active_staff": int(baseline_staff),
            "monthly_revenue": round(baseline_revenue, 2),
            "monthly_expense": round(baseline_expense, 2),
            "net_margin": round(baseline_revenue - baseline_expense, 2),
        },
        "simulated": {
            "monthly_admissions": round(sim_admissions, 1),
            "total_beds": int(sim_beds),
            "avg_los_days": round(sim_los, 2),
            "occupancy_rate_pct": sim_occ_pct,
            "avg_waiting_mins": sim_wait,
            "active_staff": int(sim_staff),
            "monthly_revenue": sim_revenue,
            "monthly_expense": sim_expense,
            "net_margin": round(sim_revenue - sim_expense, 2),
        },
        "deltas": {
            "occupancy_diff_pct": round(sim_occ_pct - base_occ_pct, 1),
            "waiting_time_diff_mins": round(sim_wait - baseline_wait, 1),
            "revenue_diff": round(sim_revenue - baseline_revenue, 2),
            "expense_diff": round(sim_expense - baseline_expense, 2),
            "net_margin_diff": round((sim_revenue - sim_expense) - (baseline_revenue - baseline_expense), 2),
        },
    }
