import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import bar_chart, line_chart, heatmap_chart
from workspaces.shared_filters import resolve_workspace_dataframe, apply_common_filters


def render() -> None:
    st.markdown("### Bed & Capacity Management")
    st.caption("Monitor hospital bed census, ward utilization, peak occupancy pressure, and hypothetical bed reallocation simulations.")

    df_raw, _ = resolve_workspace_dataframe("Bed Occupancy", ["occupied_beds", "total_beds", "occupancy_rate_pct"])
    df = apply_common_filters(df_raw, "ws03")

    if df.empty or "total_beds" not in df.columns:
        st.info("Bed capacity fields ('total_beds', 'occupied_beds', 'occupancy_rate_pct') are required. Switch to the 'Bed Occupancy' demo table or map capacity fields.")
        return

    latest_dt = df["date"].max() if "date" in df.columns else None
    snap = df[df["date"] == latest_dt] if latest_dt is not None else df

    total_cap = int(snap["total_beds"].sum())
    occ_beds = int(snap["occupied_beds"].sum()) if "occupied_beds" in snap.columns else 0
    res_beds = int(snap["reserved_beds"].sum()) if "reserved_beds" in snap.columns else 0
    avail_beds = int(snap["available_beds"].sum()) if "available_beds" in snap.columns else max(0, total_cap - occ_beds - res_beds)
    occ_rate = round((occ_beds / max(1, total_cap)) * 100, 1)

    render_kpi_row([
        {"label": "Total Bed Capacity", "value": f"{total_cap:,}", "unit": "beds", "status": "neutral", "description": "Licensed active beds"},
        {"label": "Occupied Beds", "value": f"{occ_beds:,}", "unit": "beds", "status": "warning" if occ_rate > 85 else "neutral", "description": "Current inpatient census"},
        {"label": "Available Beds", "value": f"{avail_beds:,}", "unit": "beds", "status": "positive" if avail_beds > 25 else "negative", "description": "Ready for intake"},
        {"label": "Reserved Beds", "value": f"{res_beds:,}", "unit": "beds", "status": "neutral", "description": "Scheduled transfers"},
        {"label": "Occupancy Rate", "value": occ_rate, "unit": "%", "status": "warning" if occ_rate > 85 else "positive", "description": "Latest snapshot"},
    ])

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if "department" in snap.columns:
            dept_bar = snap.groupby("department")[["occupied_beds", "available_beds", "reserved_beds"]].sum().reset_index()
            melted = dept_bar.melt(id_vars="department", var_name="Bed_Status", value_name="Beds")
            st.plotly_chart(bar_chart(melted, "department", "Beds", "Departmental Bed Allocation Breakdown", color="Bed_Status", barmode="stack"), width='stretch')
    with c2:
        if "date" in df.columns and "department" in df.columns and "occupancy_rate_pct" in df.columns:
            recent = df[df["date"] >= (df["date"].max() - pd.Timedelta(days=14))]
            piv = recent.pivot_table(index="department", columns="date", values="occupancy_rate_pct", aggfunc="mean").round(1)
            piv.columns = [c.strftime("%m-%d") for c in piv.columns]
            st.plotly_chart(heatmap_chart(piv, "14-Day Departmental Occupancy Heatmap (%)", color_scale="Tealgrn"), width='stretch')

    st.markdown("#### Hypothetical Bed & Stay Capacity Simulator")
    s1, s2, s3 = st.columns(3)
    with s1:
        admit_chg = st.slider("Admission Volume Change (%)", -30, 50, 10, key="ws03_adm_chg")
    with s2:
        bed_chg = st.slider("Net Bed Capacity Adjustment", -40, 80, 0, key="ws03_bed_chg")
    with s3:
        los_chg = st.slider("Average Length of Stay Change (%)", -25, 25, -5, key="ws03_los_chg")

    sim_cap = max(1, total_cap + bed_chg)
    sim_occ = occ_beds * (1 + admit_chg / 100.0) * (1 + los_chg / 100.0)
    sim_rate = round((sim_occ / sim_cap) * 100, 1)
    delta_rate = round(sim_rate - occ_rate, 1)

    st.info(
        f"**HYPOTHETICAL SIMULATION RESULT:** Adjusting admissions by **{admit_chg:+d}%**, beds by **{bed_chg:+d}**, and ALOS by **{los_chg:+d}%** "
        f"yields a projected occupancy rate of **{sim_rate:.1f}%** ({delta_rate:+.1f}% vs. baseline {occ_rate:.1f}%), corresponding to ~**{int(round(sim_occ))}** occupied beds out of **{sim_cap}**."
    )
