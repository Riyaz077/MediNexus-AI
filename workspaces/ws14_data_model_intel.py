import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import heatmap_chart
from core.ingestion import compute_data_quality_profile, apply_schema_mapping


def render() -> None:
    st.markdown("### Data & Model Intelligence")
    st.caption("Centralized dataset profiling, data quality completeness scoring, healthcare schema mapping, data cleaning, and executive report exports.")

    df = st.session_state.get("active_df")
    if df is None or df.empty:
        st.warning("No active dataset loaded.")
        return

    profile = compute_data_quality_profile(df)
    render_kpi_row([
        {"label": "Total Records", "value": f"{profile['rows']:,}", "unit": "rows", "status": "neutral", "description": "Active dataset rows"},
        {"label": "Total Fields", "value": f"{profile['columns']:,}", "unit": "cols", "status": "neutral", "description": "Schema attributes"},
        {"label": "Completeness Score", "value": profile["completeness_score"], "unit": "%", "status": "positive" if profile["completeness_score"] >= 95 else "warning", "description": "Non-null cell ratio"},
        {"label": "Duplicate Records", "value": profile["duplicate_rows"], "unit": "rows", "status": "warning" if profile["duplicate_rows"] > 0 else "positive", "description": "Exact row matches"},
    ])

    st.markdown("---")
    t_prof, t_map, t_clean, t_corr = st.tabs([
        "Data Quality & Column Profile",
        "Intelligent Healthcare Schema Mapping",
        "Non-Destructive Data Cleaning",
        "Numeric Correlation Matrix",
    ])

    with t_prof:
        st.dataframe(profile["column_profile"], width='stretch', hide_index=True)
        st.download_button(
            "Download Data Quality Audit Report (CSV)",
            data=profile["column_profile"].to_csv(index=False).encode("utf-8"),
            file_name="medinexus_data_quality_report.csv",
            mime="text/csv",
        )

    with t_map:
        st.write("Map active dataset columns to canonical MediNexus AI healthcare fields:")
        current_map = st.session_state.get("schema_mapping", {})
        cols_with_none = ["(Unmapped)"] + df.columns.tolist()
        updated_map = {}
        key_fields = ["patient_id", "department", "admission_date", "discharge_date", "length_of_stay", "waiting_time", "total_bill", "payment_amount", "treatment_cost", "claim_status", "satisfaction_score"]
        m_cols = st.columns(3)
        for idx, std_f in enumerate(key_fields):
            with m_cols[idx % 3]:
                cur = current_map.get(std_f, "(Unmapped)")
                default_idx = cols_with_none.index(cur) if cur in cols_with_none else 0
                sel = st.selectbox(f"Standard: `{std_f}`", cols_with_none, index=default_idx, key=f"map_{std_f}")
                if sel != "(Unmapped)":
                    updated_map[std_f] = sel

        if st.button("Apply Schema Mapping Across All 14 Workspaces", type="primary", key="ws14_apply_map"):
            st.session_state["schema_mapping"] = updated_map
            st.session_state["active_df"] = apply_schema_mapping(df, updated_map)
            st.success("Schema mapping updated across all workspaces.")
            st.rerun()

    with t_clean:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Remove Exact Duplicate Rows", key="ws14_dedup"):
                st.session_state["active_df"] = df.drop_duplicates().reset_index(drop=True)
                st.success("Duplicates removed.")
                st.rerun()
        with c2:
            if st.button("Restore Original Unmodified Dataset", key="ws14_restore"):
                raw = st.session_state.get("raw_uploaded_df")
                if raw is not None:
                    st.session_state["active_df"] = raw.copy()
                    st.success("Original dataset restored.")
                    st.rerun()

    with t_corr:
        num_df = df.select_dtypes(include=["number"])
        if num_df.shape[1] >= 2:
            corr = num_df.corr().round(2)
            st.plotly_chart(heatmap_chart(corr, "Feature Correlation Matrix (Pearson r)", color_scale="RdBu"), width='stretch')
        else:
            st.info("At least two numeric columns are required to compute a correlation matrix.")
