import streamlit as st


def render_kpi_row(cards: list[dict]) -> None:
    if not cards:
        return
    cols = st.columns(len(cards))
    for col, c in zip(cols, cards):
        val = c.get("value")
        unit = c.get("unit", "")
        delta = c.get("delta", "")
        status = c.get("status", "neutral")  # positive, negative, warning, neutral
        desc = c.get("description", "")

        if val is None or val == "":
            display_val = "N/A"
            display_unit = ""
            badge_cls = "mn-badge-neu"
            badge_txt = "Unavailable"
        else:
            display_val = str(val)
            display_unit = unit
            if status == "positive":
                badge_cls = "mn-badge-pos"
            elif status == "negative":
                badge_cls = "mn-badge-neg"
            elif status == "warning":
                badge_cls = "mn-badge-warn"
            else:
                badge_cls = "mn-badge-neu"
            badge_txt = delta if delta else "Active"

        html = f"""
        <div class="mn-kpi-card">
            <div class="mn-kpi-label">{c.get("label", "Metric")}</div>
            <div class="mn-kpi-value-row">
                <span class="mn-kpi-value">{display_val}</span>
                <span class="mn-kpi-unit">{display_unit}</span>
            </div>
            <div class="mn-kpi-meta">
                <span>{desc}</span>
                <span class="{badge_cls}">{badge_txt}</span>
            </div>
        </div>
        """
        with col:
            st.markdown(html, unsafe_allow_html=True)
