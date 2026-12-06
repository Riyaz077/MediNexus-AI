from fastapi import APIRouter, HTTPException
import pandas as pd
from backend.schemas.analytics import DatasetPayload, ForecastRequest, SimulationRequest
from core.analytics_engine import (
    compute_hospital_summary,
    compute_billing_metrics,
    compute_claims_metrics,
    run_digital_twin_simulation,
    safe_mean,
    safe_sum,
)
from core.ingestion import compute_data_quality_profile
from core.ml_engine import run_time_series_forecast
from core.recommendation_engine import generate_business_recommendations

router = APIRouter(prefix="/analytics", tags=["Healthcare Analytics"])


def _to_df(records: list[dict]) -> pd.DataFrame:
    if not records:
        raise HTTPException(status_code=400, detail="Records payload cannot be empty.")
    return pd.DataFrame(records)


@router.post("/hospital-summary")
def hospital_summary(payload: DatasetPayload):
    df = _to_df(payload.records)
    return compute_hospital_summary(df)


@router.post("/patient-flow")
def patient_flow(payload: DatasetPayload):
    df = _to_df(payload.records)
    return {
        "total_episodes": len(df),
        "avg_los_days": safe_mean(df["length_of_stay"]) if "length_of_stay" in df.columns else None,
        "avg_waiting_mins": safe_mean(df["waiting_time"]) if "waiting_time" in df.columns else None,
    }


@router.post("/bed-occupancy")
def bed_occupancy(payload: DatasetPayload):
    df = _to_df(payload.records)
    return {
        "total_beds": safe_sum(df["total_beds"]) if "total_beds" in df.columns else None,
        "occupied_beds": safe_sum(df["occupied_beds"]) if "occupied_beds" in df.columns else None,
        "mean_occupancy_pct": safe_mean(df["occupancy_rate_pct"]) if "occupancy_rate_pct" in df.columns else None,
    }


@router.post("/financial")
def financial_analytics(payload: DatasetPayload):
    df = _to_df(payload.records)
    rev = safe_sum(df["payment_amount"]) if "payment_amount" in df.columns else None
    cost = safe_sum(df["treatment_cost"]) if "treatment_cost" in df.columns else None
    return {
        "recognized_revenue": rev,
        "treatment_cost": cost,
        "net_operating_margin": (rev - cost) if (rev is not None and cost is not None) else None,
    }


@router.post("/billing")
def medical_billing(payload: DatasetPayload):
    return compute_billing_metrics(_to_df(payload.records))


@router.post("/insurance-claims")
def insurance_claims(payload: DatasetPayload):
    return compute_claims_metrics(_to_df(payload.records))


@router.post("/pharmacy")
def pharmacy_analytics(payload: DatasetPayload):
    df = _to_df(payload.records)
    low = int((df["stock_level"] <= df["reorder_threshold"]).sum()) if {"stock_level", "reorder_threshold"}.issubset(df.columns) else None
    return {
        "total_skus": len(df),
        "total_units": safe_sum(df["stock_level"]) if "stock_level" in df.columns else None,
        "low_stock_count": low,
    }


@router.post("/laboratory")
def laboratory_analytics(payload: DatasetPayload):
    df = _to_df(payload.records)
    return {
        "total_tests": len(df),
        "mean_tat_mins": safe_mean(df["turnaround_time_mins"]) if "turnaround_time_mins" in df.columns else None,
    }


@router.post("/workforce")
def workforce_analytics(payload: DatasetPayload):
    df = _to_df(payload.records)
    return {
        "total_records": len(df),
        "total_hours": safe_sum(df["hours_worked"]) if "hours_worked" in df.columns else None,
        "total_payroll": safe_sum(df["staff_cost"]) if "staff_cost" in df.columns else None,
    }


@router.post("/forecast")
def predictive_forecast(req: ForecastRequest):
    df = _to_df(req.records)
    res = run_time_series_forecast(df, req.date_column, req.value_column, req.freq, req.horizon)
    if "error" in res:
        raise HTTPException(status_code=422, detail=res["error"])
    return {
        "metric_label": res["metric_label"],
        "metrics": res["metrics"],
        "forecast_dates": [str(d) for d in res["future_dates"]],
        "forecast_values": [float(v) for v in res["future_values"]],
    }


@router.post("/recommendations")
def recommendations(payload: DatasetPayload):
    return {"recommendations": generate_business_recommendations(_to_df(payload.records))}


@router.post("/simulation")
def simulation(req: SimulationRequest):
    return run_digital_twin_simulation(**req.model_dump())


@router.post("/data-quality")
def data_quality(payload: DatasetPayload):
    prof = compute_data_quality_profile(_to_df(payload.records))
    prof["column_profile"] = prof["column_profile"].to_dict(orient="records")
    return prof
