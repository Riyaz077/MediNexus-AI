import base64
import os
import streamlit as st
from core.config import APP_VERSION, WORKSPACE_GROUPS


def _logo_svg_html() -> str:
    if os.path.exists("assets/logo.svg"):
        with open("assets/logo.svg", "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f'<img src="data:image/svg+xml;base64,{b64}" style="width:100%; max-width:235px; margin-bottom:6px;" alt="MediNexus AI"/>'
    return "### MediNexus AI"


def render_enterprise_sidebar() -> str:
    if "active_workspace" not in st.session_state:
        st.session_state["active_workspace"] = "Hospital Command Center"

    with st.sidebar:
        st.markdown(_logo_svg_html(), unsafe_allow_html=True)
        st.markdown('<hr style="border-color:#243249; margin:6px 0 10px 0;"/>', unsafe_allow_html=True)

        # Render grouped workspace navigation using clean radio selection with session persistence
        # We build a single unified option list while displaying group headers visually
        all_options = []
        for grp_items in WORKSPACE_GROUPS.values():
            all_options.extend(grp_items)

        current_ws = st.session_state["active_workspace"]
        if current_ws not in all_options:
            current_ws = all_options[0]

        # Group-by-group clean button/selection navigation
        for group_title, items in WORKSPACE_GROUPS.items():
            st.markdown(f'<div class="sidebar-group-label">{group_title}</div>', unsafe_allow_html=True)
            for idx, item in enumerate(items, start=1):
                is_active = (item == st.session_state["active_workspace"])
                label = f"{idx:02d}. {item}"
                btn_type = "primary" if is_active else "secondary"
                if st.button(
                    label,
                    key=f"nav_ws_{group_title}_{idx}",
                    width='stretch',
                    type=btn_type,
                ):
                    st.session_state["active_workspace"] = item
                    st.rerun()

        st.markdown('<hr style="border-color:#243249; margin:14px 0 10px 0;"/>', unsafe_allow_html=True)

        ds_name = st.session_state.get("active_dataset_name", "Unified Hospital Operations")
        data_mode = st.session_state.get("data_mode", "Demo Synthetic")
        status_color = "#22C55E" if data_mode == "Uploaded Dataset" else "#38BDF8"

        footer_box = f"""
        <div style="background:#111B2E; border:1px solid #243249; border-radius:8px; padding:10px 12px; font-size:0.75rem; color:#94A3B8;">
            <div style="color:#F1F5F9; font-weight:600; margin-bottom:4px;">System & Data Telemetry</div>
            <div>Dataset: <span style="color:#CBD5E1;">{ds_name[:26]}</span></div>
            <div>Source: <span style="color:{status_color}; font-weight:600;">{data_mode}</span></div>
            <div>Environment: <span style="color:#CBD5E1;">HOSP-001 Enterprise</span></div>
            <div>Release: <span style="color:#CBD5E1;">{APP_VERSION}</span></div>
            <div>Status: <span style="color:#22C55E; font-weight:600;">Operational</span></div>
        </div>
        """
        st.markdown(footer_box, unsafe_allow_html=True)

    return st.session_state["active_workspace"]
