"""Einstellungen – Profil, Projekt-Theme, Passwort."""
from __future__ import annotations
import streamlit as st
from src.auth import require_login
from src.config import PATH_PROFILE
from src.github_db import read_json, write_json, now_iso
from src.theme import apply_theme, page_header

apply_theme()
user  = require_login()
uname = user["username"]

page_header("Einstellungen", "Profil und App-Einstellungen", "⚙️")

profile = read_json(PATH_PROFILE(), default={}) or {}

tab_profil, tab_app = st.tabs(["👤 Profil", "ℹ️ Info"])

with tab_profil:
    st.markdown("#### Dein Profil")
    display_name = st.text_input("Anzeigename",
                                  value=profile.get("display_name", user.get("display_name", "")))

    st.divider()
    st.markdown("#### Standard-Einstellungen für neue Projekte")

    from src.pptx_builder import THEMES
    default_theme    = st.selectbox("Standard-Farbthema", list(THEMES.keys()),
                                    index=(list(THEMES.keys()).index(profile.get("default_theme","Klinik (Blau-Weiß)")) if profile.get("default_theme","Klinik (Blau-Weiß)") in THEMES else 0))
    default_language = st.selectbox("Standard-Sprache",
                                    ["Deutsch", "Englisch", "Spanisch", "Französisch"],
                                    index=["Deutsch", "Englisch", "Spanisch", "Französisch"].index(
                                        profile.get("default_language", "Deutsch")))

    if st.button("💾 Speichern", type="primary"):
        profile.update({
            "display_name":    display_name.strip(),
            "default_theme":   default_theme,
            "default_language": default_language,
            "updated":         now_iso(),
        })
        write_json(PATH_PROFILE(), profile, commit_msg="update profile")
        st.success("✅ Einstellungen gespeichert!")

with tab_app:
    st.markdown("#### ✦ PräsentiX")
    st.markdown("""
    <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:1.2rem 1.5rem">
      <div style="font-weight:600;color:#0f172a;margin-bottom:.8rem">Über diese App</div>
      <div style="color:#475569;font-size:.92rem;line-height:1.7">
        <strong>PräsentiX</strong> ist ein KI-gestützter PowerPoint-Generator.<br><br>
        <strong>So funktioniert's:</strong><br>
        1. Erstelle ein Projekt mit dem Wizard (Thema, Ziel, Zielgruppe)<br>
        2. Lade deine Quellen hoch (PDF, DOCX, TXT, MD)<br>
        3. Lass die KI einen Aufbau vorschlagen<br>
        4. Passe den Aufbau an und generiere den vollständigen Inhalt<br>
        5. Verbessere per Chat und lade die fertige PPTX herunter<br><br>
        <strong>Daten:</strong> Alle Inhalte werden ausschließlich aus deinen Quellen generiert.
        Projektdaten werden sicher in deinem GitHub-Repository gespeichert.
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()
    st.markdown("#### Aktives Projekt")
    active = st.session_state.get("active_project")
    if active:
        st.success(f"📁 **{active['name']}** ist aktiv")
        if st.button("Projekt wechseln"):
            st.switch_page("pages/projekte.py")
    else:
        st.info("Kein aktives Projekt ausgewählt.")
        if st.button("→ Zu den Projekten", type="primary"):
            st.switch_page("pages/projekte.py")
