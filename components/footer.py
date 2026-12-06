import streamlit as st
from core.config import FOOTER_CREDIT


def render_application_footer() -> None:
    st.markdown(
        f'<div class="mn-app-footer">{FOOTER_CREDIT}</div>',
        unsafe_allow_html=True,
    )
