# MediNexus AI — Intelligent Hospital Operations & Healthcare Business Analytics Platform

**Transform Healthcare Data Into Intelligent Decisions.**

MediNexus AI is an enterprise-grade hospital decision-support, operational analytics, financial intelligence, predictive machine learning, and hospital digital twin simulation platform built with Python, Streamlit, FastAPI, SQLite/SQLAlchemy, Scikit-Learn, Statsmodels, and Plotly.

> **Disclaimer:** MediNexus AI is an operational, financial, and planning decision-support platform. It is not an autonomous medical diagnosis, treatment, or clinical decision-making system. Default datasets are synthetically generated for demonstration purposes.

---

## Architecture Overview

```
MediNexus_AI/
├── app.py                     # Main Streamlit application entrypoint & session router
├── requirements.txt           # Python 3.11+ dependencies
├── .streamlit/
│   └── config.toml            # Enterprise dark theme configuration
├── assets/
│   ├── favicon.svg            # Custom geometric medical intelligence SVG favicon
│   ├── logo.svg               # Custom SVG brand mark & wordmark
│   ├── logo.png               # Generated PNG raster logo mark
│   └── styles.css             # Enterprise dark UI design system
├── core/
│   ├── config.py              # Constants, palette, workspace definitions, schema dictionary
│   ├── synthetic_data.py      # 14 interconnected realistic hospital datasets generator
│   ├── ingestion.py           # Multi-format data loader (CSV, XLSX, JSON, Parquet, XML, ZIP, SQLite)
│   ├── analytics_engine.py    # Descriptive, diagnostic, financial, and operational analytics
│   ├── ml_engine.py           # Forecasting, classification, clustering & anomaly detection
│   ├── recommendation_engine.py # Rule-based evidence-grounded business recommendation engine
│   └── database.py            # SQLite persistence & SQLAlchemy engine
├── components/
│   ├── header.py              # Global enterprise horizontal navbar & inline uploader
│   ├── sidebar.py             # 14-workspace structured navigation & system status footer
│   ├── kpi_cards.py           # Standardized enterprise KPI card renderer
│   ├── charts.py              # Consistent Plotly dark-mode visualization suite
│   └── footer.py              # Persistent application footer
├── workspaces/                # All 14 modular analytical workspaces
│   ├── ws01_command_center.py
│   ├── ws02_patient_flow.py
│   ├── ws03_bed_capacity.py
│   ├── ws04_clinical_ops.py
│   ├── ws05_financial_intel.py
│   ├── ws06_medical_billing.py
│   ├── ws07_insurance_claims.py
│   ├── ws08_pharmacy_inventory.py
│   ├── ws09_laboratory_ops.py
│   ├── ws10_workforce_analytics.py
│   ├── ws11_patient_experience.py
│   ├── ws12_predictive_analytics.py
│   ├── ws13_digital_twin.py
│   └── ws14_data_model_intel.py
└── backend/                   # Standalone FastAPI REST Analytics Service
    ├── main.py                # FastAPI app initialization, CORS & health routes
    ├── schemas/analytics.py   # Pydantic request & response validation models
    └── routers/analytics.py   # All 14 analytical & simulation POST endpoints
```

---

## Quick Start

### 1. Install Dependencies (Python 3.11+)
```bash
pip install -r requirements.txt
```

### 2. Run the Streamlit Enterprise Platform
```bash
streamlit run app.py
```

### 3. Run the FastAPI Backend Service (Optional / Parallel)
```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive API docs will be available at `http://localhost:8000/docs`.

---

Designed and Developed by Mohamed Riyaz S.
# MediNexus-AI
