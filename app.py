"""PräsentiX — KI-gestützter PowerPoint-Generator. v20260531_111259"""
from __future__ import annotations
import streamlit as st

st.set_page_config(
    page_title="PräsentiX",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

pg = st.navigation([
    st.Page("pages/home.py",          title="Übersicht",      icon="🏠", default=True),
    st.Page("pages/projekte.py",      title="Projekte",       icon="📁"),
    st.Page("pages/editor.py",        title="Editor",         icon="✏️"),
    st.Page("pages/einstellungen.py", title="Einstellungen",  icon="⚙️"),
], position="sidebar")

from src.auth import require_login
from src.theme import apply_theme

apply_theme()
require_login()

with st.sidebar:
    st.markdown(
        """<div style="padding:.5rem 0 .4rem">
          <div style="font-family:'Fraunces',serif;font-size:1.15rem;
            font-weight:700;color:rgba(255,255,255,.95);letter-spacing:-.02em">
            ✦ PräsentiX</div>
          <div style="font-size:.68rem;color:rgba(255,255,255,.45);margin-top:.1rem">
            KI-PowerPoint-Generator</div>
        </div>""",
        unsafe_allow_html=True,
    )

    active = st.session_state.get("active_project")
    if active:
        st.markdown(
            f"""<div style="background:rgba(59,130,246,.15);border:1px solid
              rgba(59,130,246,.3);border-radius:8px;padding:.45rem .8rem;margin:.4rem 0">
              <div style="font-size:.72rem;color:rgba(59,130,246,.9);font-weight:600">
                📁 AKTIVES PROJEKT</div>
              <div style="font-size:.82rem;color:rgba(255,255,255,.85);margin-top:.1rem">
                {active.get('name','?')}</div>
            </div>""",
            unsafe_allow_html=True,
        )

pg.run()
