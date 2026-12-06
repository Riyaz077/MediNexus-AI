import base64
import os
import streamlit as st
from core.config import APP_TITLE, APP_SUBTITLE
from core.synthetic_data import generate_all_demo_datasets
from core.database import persist_datasets_to_sqlite
from core.ingestion import auto_detect_schema_mapping
from components.sidebar import render_enterprise_sidebar
from components.header import render_enterprise_header
from components.footer import render_application_footer

from workspaces import (
    ws01_command_center,
    ws02_patient_flow,
    ws03_bed_capacity,
    ws04_clinical_ops,
    ws05_financial_intel,
    ws06_medical_billing,
    ws07_insurance_claims,
    ws08_pharmacy_inventory,
    ws09_laboratory_ops,
    ws10_workforce_analytics,
    ws11_patient_experience,
    ws12_predictive_analytics,
    ws13_digital_twin,
    ws14_data_model_intel,
)

BUILTIN_FAVICON_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
    "<rect width='32' height='32' rx='8' fill='#0D1424'/>"
    "<path d='M16 7v18M7 16h18' stroke='#38BDF8' stroke-width='3.5' stroke-linecap='round'/>"
    "</svg>"
)

BUILTIN_FAVICON_DATA_URI = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
    "%3Crect width='32' height='32' rx='8' fill='%230D1424'/%3E"
    "%3Cpath d='M16 7v18M7 16h18' stroke='%2338BDF8' stroke-width='3.5' stroke-linecap='round'/%3E"
    "%3C/svg%3E"
)

st.set_page_config(
    page_title=f"{APP_TITLE} — {APP_SUBTITLE}",
    page_icon=BUILTIN_FAVICON_SVG,
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_assets_and_favicon() -> None:
    if os.path.exists("assets/styles.css"):
        with open("assets/styles.css", "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

    if os.path.exists("assets/favicon.svg"):
        with open("assets/favicon.svg", "rb") as f:
            b64_fav = base64.b64encode(f.read()).decode("utf-8")
        favicon_href = f"data:image/svg+xml;base64,{b64_fav}"
    else:
        favicon_href = BUILTIN_FAVICON_DATA_URI

    st.markdown(
        f'<link rel="icon" type="image/svg+xml" href="{favicon_href}">',
        unsafe_allow_html=True,
    )


def init_session_state() -> None:
    if "demo_datasets" not in st.session_state:
        os.makedirs("data", exist_ok=True)
        datasets = generate_all_demo_datasets(seed=42)
        persist_datasets_to_sqlite(datasets, "data/medinexus_demo.db")
        st.session_state["demo_datasets"] = datasets
        master = datasets["Unified Hospital Operations (Master)"].copy()
        st.session_state["active_df"] = master
        st.session_state["raw_uploaded_df"] = master.copy()
        st.session_state["active_dataset_name"] = "Unified Hospital Operations (Master)"
        st.session_state["data_mode"] = "Demo Synthetic"
        st.session_state["schema_mapping"] = auto_detect_schema_mapping(master)


WORKSPACE_ROUTER = {
    "Hospital Command Center": ws01_command_center.render,
    "Patient Flow Intelligence": ws02_patient_flow.render,
    "Bed & Capacity Management": ws03_bed_capacity.render,
    "Clinical Operations Analytics": ws04_clinical_ops.render,
    "Healthcare Financial Intelligence": ws05_financial_intel.render,
    "Medical Billing & Revenue Analytics": ws06_medical_billing.render,
    "Insurance Claims Intelligence": ws07_insurance_claims.render,
    "Pharmacy & Inventory Intelligence": ws08_pharmacy_inventory.render,
    "Laboratory Operations Intelligence": ws09_laboratory_ops.render,
    "Healthcare Workforce Analytics": ws10_workforce_analytics.render,
    "Patient Experience Intelligence": ws11_patient_experience.render,
    "Predictive Healthcare Analytics": ws12_predictive_analytics.render,
    "Hospital Digital Twin & Scenario Studio": ws13_digital_twin.render,
    "Data & Model Intelligence": ws14_data_model_intel.render,
}


def main() -> None:
    inject_assets_and_favicon()
    init_session_state()
    active_workspace = render_enterprise_sidebar()
    render_enterprise_header(active_workspace)
    render_fn = WORKSPACE_ROUTER.get(active_workspace, ws01_command_center.render)
    render_fn()
    render_application_footer()


if __name__ == "__main__":
    main()