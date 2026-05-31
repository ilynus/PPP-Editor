"""Home – Übersicht und Schnellstart."""
from __future__ import annotations
import streamlit as st
from src.auth import require_login
from src.github_db import read_json
from src.config import PATH_PROJECTS
from src.theme import apply_theme, page_header

apply_theme()
user  = require_login()
uname = user["username"]

page_header("Willkommen!", f"Hallo {user['display_name']} 👋", "✦")

projects = read_json(PATH_PROJECTS(), default=[]) or []
active   = st.session_state.get("active_project")

# ── Stats ────────────────────────────────────────────────────
c1, c2, c3 = st.columns(3)
c1.metric("📁 Projekte", len(projects))
total_slides = sum(
    len(p.get("presentation", {}).get("slides", []))
    for p in projects
)
c2.metric("🗂️ Folien (gesamt)", total_slides)
c3.metric("✅ Aktives Projekt", active["name"] if active else "–")

st.divider()

# ── Schnellstart ─────────────────────────────────────────────
st.markdown("### 🚀 Schnellstart")

col_a, col_b = st.columns(2)

with col_a:
    st.markdown("""
    <div style="background:white;border:1px solid #e2e8f0;border-radius:12px;
      padding:1.4rem;box-shadow:0 1px 3px rgba(0,0,0,.06)">
      <div style="font-size:1.5rem;margin-bottom:.5rem">📁</div>
      <div style="font-weight:600;color:#0f172a;margin-bottom:.3rem">
        Neues Projekt erstellen</div>
      <div style="color:#64748b;font-size:.9rem">
        Starte mit dem Wizard – beantworte ein paar Fragen,
        lade Quellen hoch und generiere deine erste Präsentation.
      </div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("➕ Neues Projekt", type="primary", use_container_width=True):
        st.session_state["goto_new_project"] = True
        st.switch_page("pages/projekte.py")

with col_b:
    st.markdown("""
    <div style="background:white;border:1px solid #e2e8f0;border-radius:12px;
      padding:1.4rem;box-shadow:0 1px 3px rgba(0,0,0,.06)">
      <div style="font-size:1.5rem;margin-bottom:.5rem">✏️</div>
      <div style="font-weight:600;color:#0f172a;margin-bottom:.3rem">
        Präsentation bearbeiten</div>
      <div style="color:#64748b;font-size:.9rem">
        Wähle ein bestehendes Projekt und verfeinere deine
        Präsentation mit KI-Unterstützung.
      </div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("✏️ Zum Editor", use_container_width=True, disabled=not active):
        st.switch_page("pages/editor.py")

st.divider()

# ── Letzte Projekte ───────────────────────────────────────────
if projects:
    st.markdown("### 📂 Deine Projekte")
    for p in projects[-6:][::-1]:
        col1, col2, col3 = st.columns([4, 2, 1])
        with col1:
            slide_count = len(p.get("presentation", {}).get("slides", []))
            st.markdown(
                f"**{p['name']}**  "
                f"<span style='color:#64748b;font-size:.85rem'>"
                f"· {slide_count} Folien · {p.get('topic', '–')}</span>",
                unsafe_allow_html=True
            )
        with col2:
            st.caption(p.get("created", "")[:10])
        with col3:
            if st.button("Öffnen", key=f"open_{p['id']}", use_container_width=True):
                st.session_state["active_project"] = p
                st.switch_page("pages/editor.py")
else:
    st.info("Noch keine Projekte. Erstelle dein erstes Projekt mit dem Schnellstart oben! 🎉")
