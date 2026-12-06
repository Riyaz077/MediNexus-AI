import base64
import os
import streamlit as st
from core.config import APP_TITLE, WORKSPACE_GROUPS
from core.ingestion import (
    SUPPORTED_EXTENSIONS,
    inspect_uploaded_container,
    parse_uploaded_file,
    auto_detect_schema_mapping,
    apply_schema_mapping,
)


def _get_svg_data_uri(svg_path: str) -> str:
    if os.path.exists(svg_path):
        with open(svg_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f"data:image/svg+xml;base64,{b64}"
    return ""


def _find_workspace_group(workspace_name: str) -> str:
    for grp, items in WORKSPACE_GROUPS.items():
        if workspace_name in items:
            return grp.title()
    return "Enterprise Intelligence"


def render_enterprise_header(active_workspace: str) -> None:
    df_active = st.session_state.get("active_df")
    dataset_name = st.session_state.get("active_dataset_name", "Synthetic Hospital Master")
    data_mode = st.session_state.get("data_mode", "Demo Synthetic")
    rows = len(df_active) if df_active is not None else 0
    cols = len(df_active.columns) if df_active is not None else 0
    group_label = _find_workspace_group(active_workspace)
    dot_class = "mn-dot-online" if data_mode == "Uploaded Dataset" else "mn-dot-demo"

    logo_uri = _get_svg_data_uri("assets/favicon.svg")
    logo_img_html = f'<img src="{logo_uri}" width="34" height="34" style="border-radius:7px;" alt="MediNexus AI"/>' if logo_uri else ""

    header_html = f"""
    <div class="mn-header">
    <div class="mn-header-left">
            <div>
                <div class="mn-header-title">MediNexus AI</div>
                <div class="mn-header-sub">Healthcare Intelligence Platform</div>
            </div>
        </div>
        <div class="mn-header-center">
            <div class="mn-breadcrumb">Hospital Intelligence &nbsp;/&nbsp; HOSP-001 Enterprise</div>
            <div class="mn-workspace-active">Hospital Command Center</div>
        </div>
        <div class="mn-header-right">
            <div class="mn-pill">
                <span class="mn-dot-demo"></span>
                <strong>Unified Hospital Operations (Master)</strong>
            </div>
            <div class="mn-pill">
                <span>920 rows &times; 24 cols</span>
            </div>
            <div class="mn-pill">
                <span class="mn-dot-online"></span>
                <span>Engine Ready</span>
            </div>
        </div>
    </div>
    """
    st.markdown(header_html, unsafe_allow_html=True)

    # Compact Global Data Control Bar right beneath header
    with st.expander("Global Dataset Ingestion, Demo Switcher & Operational Settings", expanded=False):
        c1, c2, c3 = st.columns([2.2, 1.5, 1.3])
        with c1:
            uploaded = st.file_uploader(
                "Upload Healthcare Dataset (CSV, XLSX, XLS, JSON, JSONL, Parquet, TXT, XML, ZIP, SQLite/DB)",
                type=SUPPORTED_EXTENSIONS,
                key="global_header_uploader",
            )
            if uploaded is not None:
                file_bytes = uploaded.getvalue()
                file_sig = f"{uploaded.name}_{len(file_bytes)}"
                meta = inspect_uploaded_container(uploaded.name, file_bytes)
                if meta.get("error"):
                    st.error(meta["error"])
                else:
                    sub_item = None
                    txt_delim = ","
                    if meta["sub_items"]:
                        sub_item = st.selectbox(
                            "Select Worksheet / Archive File / SQLite Table",
                            options=meta["sub_items"],
                            key="global_sub_item_select",
                        )
                    if meta["ext"] == "txt":
                        txt_delim = st.selectbox("TXT Delimiter", [",", "\t", "|", ";"], key="global_txt_delim")

                    if st.button("Activate Uploaded Dataset", type="primary", key="btn_activate_upload"):
                        parsed_df, err = parse_uploaded_file(uploaded.name, file_bytes, sub_item=sub_item, txt_delimiter=txt_delim)
                        if err:
                            st.error(err)
                        elif parsed_df is not None and not parsed_df.empty:
                            detected_map = auto_detect_schema_mapping(parsed_df)
                            mapped_df = apply_schema_mapping(parsed_df, detected_map)
                            st.session_state["raw_uploaded_df"] = parsed_df.copy()
                            st.session_state["active_df"] = mapped_df
                            st.session_state["schema_mapping"] = detected_map
                            label = f"{uploaded.name}" + (f" [{sub_item}]" if sub_item else "")
                            st.session_state["active_dataset_name"] = label
                            st.session_state["data_mode"] = "Uploaded Dataset"
                            st.session_state["last_upload_sig"] = file_sig
                            st.success(f"Loaded '{label}' ({len(mapped_df):,} records, {len(detected_map)} healthcare fields auto-mapped).")
                            st.rerun()
                        else:
                            st.warning("Uploaded file parsed as empty.")

        with c2:
            demo_bundle = st.session_state.get("demo_datasets", {})
            demo_names = list(demo_bundle.keys())
            selected_demo = st.selectbox(
                "Switch Demo Hospital Table",
                options=demo_names,
                index=0,
                key="header_demo_selector",
            )
            b_col1, b_col2 = st.columns(2)
            with b_col1:
                if st.button("Load Demo Table", key="btn_load_demo_table"):
                    st.session_state["active_df"] = demo_bundle[selected_demo].copy()
                    st.session_state["raw_uploaded_df"] = demo_bundle[selected_demo].copy()
                    st.session_state["active_dataset_name"] = selected_demo
                    st.session_state["data_mode"] = "Demo Synthetic"
                    st.session_state["schema_mapping"] = auto_detect_schema_mapping(st.session_state["active_df"])
                    st.rerun()
            with b_col2:
                if st.button("Reset All Demo", key="btn_reset_demo"):
                    st.session_state["active_df"] = demo_bundle["Unified Hospital Operations (Master)"].copy()
                    st.session_state["raw_uploaded_df"] = demo_bundle["Unified Hospital Operations (Master)"].copy()
                    st.session_state["active_dataset_name"] = "Unified Hospital Operations (Master)"
                    st.session_state["data_mode"] = "Demo Synthetic"
                    st.session_state["schema_mapping"] = auto_detect_schema_mapping(st.session_state["active_df"])
                    st.rerun()

        with c3:
            st.markdown("**Operational Thresholds**")
            st.session_state["cfg_occ_threshold"] = st.slider(
                "Occupancy Alert (%)", 70.0, 98.0, float(st.session_state.get("cfg_occ_threshold", 85.0)), 1.0, key="hdr_occ_thr"
            )
            st.session_state["cfg_wait_threshold"] = st.slider(
                "Wait Time Alert (min)", 15.0, 90.0, float(st.session_state.get("cfg_wait_threshold", 40.0)), 5.0, key="hdr_wait_thr"
            )
            st.caption("Privacy Notice: Synthetic demo mode active. Do not upload unmasked identifiable PHI.")
