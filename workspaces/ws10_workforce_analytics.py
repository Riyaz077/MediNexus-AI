import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import bar_chart
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def render() -> None:
    st.markdown("### Healthcare Workforce Analytics")
    st.caption("Analyze clinical and operational staffing levels, shift coverage, overtime utilization, and payroll cost structures.")

    df_raw, _ = resolve_workspace_dataframe("Staff Scheduling", ["employee_id", "staff_category", "hours_worked", "staff_cost"])
    df = apply_common_filters(df_raw, "ws10")

    if df.empty:
        st.warning("No workforce scheduling records available.")
        return

    unique_staff = int(df["employee_id"].nunique()) if "employee_id" in df.columns else len(df)
    total_hrs = float(df["hours_worked"].sum()) if "hours_worked" in df.columns else 0.0
    ot_hrs = float(df["overtime_hours"].sum()) if "overtime_hours" in df.columns else 0.0
    payroll = float(df["staff_cost"].sum()) if "staff_cost" in df.columns else 0.0
    ot_pct = round((ot_hrs / max(1.0, total_hrs)) * 100, 1)

    render_kpi_row([
        {"label": "Active Rostered Staff", "value": f"{unique_staff:,}", "unit": "staff", "status": "neutral", "description": "Scheduled personnel"},
        {"label": "Total Worked Hours", "value": f"{total_hrs:,.0f}", "unit": "hrs", "status": "neutral", "description": "Logged shift hours"},
        {"label": "Overtime Ratio", "value": ot_pct, "unit": "%", "status": "warning" if ot_pct > 12 else "positive", "description": f"{ot_hrs:,.0f} overtime hrs"},
        {"label": "Total Shift Payroll", "value": f"${payroll:,.0f}", "unit": "USD", "status": "neutral", "description": "Regular + overtime cost"},
    ])

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if "department" in df.columns and "staff_cost" in df.columns:
            d_cost = df.groupby("department")["staff_cost"].sum().reset_index().sort_values("staff_cost", ascending=False)
            st.plotly_chart(bar_chart(d_cost, "department", "staff_cost", "Workforce Payroll Cost by Department ($)"), width='stretch')
    with c2:
        if "staff_category" in df.columns and "hours_worked" in df.columns:
            r_hrs = df.groupby("staff_category")["hours_worked"].sum().reset_index().sort_values("hours_worked", ascending=False)
            st.plotly_chart(bar_chart(r_hrs, "staff_category", "hours_worked", "Worked Hours by Professional Category"), width='stretch')

    st.markdown("#### Staffing Capacity & Demand Sensitivity Model")
    vol_surge = st.slider("Projected Patient Volume Surge (%)", -20, 40, 15, key="ws10_surge")
    est_extra_hrs = round(total_hrs * (vol_surge / 100.0) * 0.85, 1)
    est_extra_cost = round(payroll * (vol_surge / 100.0) * 0.90, 2)
    st.info(f"**Planning Estimate:** A **{vol_surge:+d}%** patient volume shift requires approximately **{est_extra_hrs:+,.1f} clinical/support hours** (${est_extra_cost:+,.2f} shift budget impact).")
