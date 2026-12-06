from typing import Any
from pydantic import BaseModel, Field


class DatasetPayload(BaseModel):
    records: list[dict[str, Any]] = Field(..., description="Tabular healthcare records as JSON objects")


class ForecastRequest(DatasetPayload):
    date_column: str
    value_column: str | None = None
    freq: str = "D"
    horizon: int = Field(14, ge=1, le=90)


class SimulationRequest(BaseModel):
    baseline_admissions: float = 150.0
    baseline_beds: float = 320.0
    baseline_los: float = 4.1
    baseline_staff: float = 180.0
    baseline_revenue: float = 200000.0
    baseline_expense: float = 140000.0
    baseline_wait: float = 36.0
    admit_delta_pct: float = 0.0
    bed_delta: int = 0
    los_delta_days: float = 0.0
    staff_delta_pct: float = 0.0
    rev_delta_pct: float = 0.0
    cost_delta_pct: float = 0.0
