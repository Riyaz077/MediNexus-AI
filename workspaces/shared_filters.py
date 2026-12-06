import pandas as pd
import streamlit as st


def resolve_workspace_dataframe(
    preferred_demo_key: str,
    required_any_cols: list[str] | None = None,
) -> tuple[pd.DataFrame, str]:
    data_mode = st.session_state.get("data_mode", "Demo Synthetic")
    active_df = st.session_state.get("active_df")
    demo_bundle = st.session_state.get("demo_datasets", {})

    if data_mode == "Uploaded Dataset" and active_df is not None and not active_df.empty:
        return active_df.copy(), st.session_state.get("active_dataset_name", "Uploaded Dataset")

    # In Demo mode, use active_df if it already contains required columns; otherwise use domain demo table
    if active_df is not None and required_any_cols:
        if any(c in active_df.columns for c in required_any_cols):
            return active_df.copy(), st.session_state.get("active_dataset_name", "Active Dataset")

    if preferred_demo_key in demo_bundle:
        return demo_bundle[preferred_demo_key].copy(), preferred_demo_key

    return (active_df.copy() if active_df is not None else pd.DataFrame()), "Active Dataset"


def apply_common_filters(df: pd.DataFrame, key_prefix: str) -> pd.DataFrame:
    if df.empty:
        return df

    date_cols = [c for c in df.columns if "date" in c.lower() or "month" in c.lower() or "time" in c.lower() and "mins" not in c.lower() and "waiting" not in c.lower()]
    has_dept = "department" in df.columns

    if not date_cols and not has_dept:
        return df

    with st.container():
        f_cols = st.columns([1.4, 1.8, 1.0])
        filtered = df.copy()

        if has_dept:
            depts = sorted(filtered["department"].dropna().astype(str).unique().tolist())
            with f_cols[0]:
                sel_depts = st.multiselect(
                    "Filter Departments",
                    options=depts,
                    default=depts,
                    key=f"{key_prefix}_dept_filter",
                )
                if sel_depts:
                    filtered = filtered[filtered["department"].astype(str).isin(sel_depts)]

        if date_cols:
            dcol = date_cols[0]
            parsed_dates = pd.to_datetime(filtered[dcol], errors="coerce")
            valid_dates = parsed_dates.dropna()
            if len(valid_dates) > 0:
                min_d = valid_dates.min().date()
                max_d = valid_dates.max().date()
                if min_d < max_d:
                    with f_cols[1]:
                        d_range = st.date_input(
                            f"Date Range ({dcol})",
                            value=(min_d, max_d),
                            min_value=min_d,
                            max_value=max_d,
                            key=f"{key_prefix}_date_filter",
                        )
                        if isinstance(d_range, tuple) and len(d_range) == 2:
                            mask = (parsed_dates.dt.date >= d_range[0]) & (parsed_dates.dt.date <= d_range[1])
                            filtered = filtered[mask]

        with f_cols[2]:
            st.download_button(
                "Export Filtered CSV",
                data=filtered.to_csv(index=False).encode("utf-8"),
                file_name=f"medinexus_{key_prefix}_export.csv",
                mime="text/csv",
                key=f"{key_prefix}_dl_btn",
            )

    return filtered
