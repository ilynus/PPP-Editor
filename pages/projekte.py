"""Projekte – Erstellen, Verwalten, Wizard."""
from __future__ import annotations
import uuid, json
import streamlit as st
from src.auth import require_login
from src.config import PATH_PROJECTS, PATH_PROJ_META, PATH_PROJ_MATS
from src.github_db import read_json, write_json, now_iso
from src.document_loader import extract_text
from src.llm import json_complete
from src.theme import apply_theme, page_header

apply_theme()
user  = require_login()
uname = user["username"]

page_header("Projekte", "Verwalte deine Präsentationsprojekte", "📁")

# ── Hilfsfunktionen ───────────────────────────────────────────
def load_projects() -> list[dict]:
    return read_json(PATH_PROJECTS(), default=[]) or []

def save_projects(projects: list[dict]) -> bool:
    return write_json(PATH_PROJECTS(), projects, commit_msg="update projects list")


# ── State ────────────────────────────────────────────────────
if "goto_new_project" in st.session_state:
    del st.session_state["goto_new_project"]
    st.session_state["show_wizard"] = True

if "show_wizard" not in st.session_state:
    st.session_state["show_wizard"] = False
if "wizard_step" not in st.session_state:
    st.session_state["wizard_step"] = 1
if "wizard_data" not in st.session_state:
    st.session_state["wizard_data"] = {}


# ════════════════════════════════════════════════════════════════
# WIZARD: Neues Projekt
# ════════════════════════════════════════════════════════════════
def render_wizard():
    step = st.session_state["wizard_step"]
    wd   = st.session_state["wizard_data"]

    st.markdown("""
    <div style="background:linear-gradient(135deg,#eff6ff,#f0fdf4);
      border:1px solid #bfdbfe;border-radius:14px;padding:1.5rem 1.8rem;
      margin-bottom:1.5rem">
      <div style="font-weight:700;color:#1e3a5f;font-size:1.1rem">
        ✨ Neues Projekt erstellen</div>
      <div style="color:#475569;font-size:.9rem;margin-top:.3rem">
        Beantworte ein paar kurze Fragen, damit die KI eine passende Präsentation erstellen kann.
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Fortschrittsanzeige
    progress_labels = ["📝 Grundinfos", "🎯 Inhalt & Ziel", "🎨 Design", "📤 Fertig"]
    cols = st.columns(4)
    for i, (col, label) in enumerate(zip(cols, progress_labels), start=1):
        bg = "#3b82f6" if i == step else ("#e2e8f0" if i > step else "#86efac")
        fc = "white" if i <= step else "#94a3b8"
        col.markdown(
            f'<div style="background:{bg};color:{fc};border-radius:8px;'
            f'padding:.35rem .5rem;text-align:center;font-size:.78rem;font-weight:600">'
            f'{label}</div>',
            unsafe_allow_html=True
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Schritt 1: Grundinfos ──
    if step == 1:
        st.markdown("#### 📝 Über das Projekt")
        name  = st.text_input("Wie soll das Projekt heißen?",
                              value=wd.get("name", ""),
                              placeholder="z.B. Jahresbericht 2025, Produktvorstellung, ...")
        topic = st.text_input("Welches Thema hat die Präsentation?",
                              value=wd.get("topic", ""),
                              placeholder="z.B. Unternehmensergebnisse Q3, KI im Alltag, ...")
        audience = st.selectbox("Für wen ist die Präsentation?",
                                ["Kollegen / Team", "Führungskräfte / Management",
                                 "Kunden / externe Stakeholder", "Schüler / Studenten",
                                 "Allgemeines Publikum", "Sonstiges"],
                                index=["Kollegen / Team", "Führungskräfte / Management",
                                       "Kunden / externe Stakeholder", "Schüler / Studenten",
                                       "Allgemeines Publikum", "Sonstiges"].index(
                                    wd.get("audience", "Kollegen / Team")))

        col_b, _ = st.columns([1, 3])
        with col_b:
            if st.button("Weiter →", type="primary", use_container_width=True):
                wd.update({"name": name.strip() or "Mein Projekt",
                           "topic": topic.strip() or "Allgemeines Thema",
                           "audience": audience})
                st.session_state["wizard_step"] = 2
                st.rerun()

    # ── Schritt 2: Inhalt & Ziel ──
    elif step == 2:
        st.markdown("#### 🎯 Inhalt und Ziel")
        goal = st.text_area("Was soll die Präsentation erreichen / vermitteln?",
                            value=wd.get("goal", ""),
                            height=100,
                            placeholder="z.B. Die Zuschauer sollen unser neues Produkt verstehen und begeistert sein...")
        slide_count = st.slider("Ungefähr wie viele Folien soll die Präsentation haben?",
                                min_value=5, max_value=30, value=wd.get("slide_count", 12), step=1)
        lang = st.radio("In welcher Sprache?",
                        ["Deutsch", "Englisch", "Spanisch", "Französisch", "Sonstiges"],
                        horizontal=True,
                        index=["Deutsch", "Englisch", "Spanisch", "Französisch", "Sonstiges"].index(
                            wd.get("language", "Deutsch")))
        extra = st.text_area("Weitere Wünsche oder Hinweise? (optional)",
                             value=wd.get("extra", ""),
                             height=80,
                             placeholder="z.B. Bitte viele Grafiken, keine langen Texte, ...")

        c1, c2, _ = st.columns([1, 1, 2])
        with c1:
            if st.button("← Zurück", use_container_width=True):
                st.session_state["wizard_step"] = 1
                st.rerun()
        with c2:
            if st.button("Weiter →", type="primary", use_container_width=True):
                wd.update({"goal": goal.strip() or "Allgemeine Präsentation",
                           "slide_count": slide_count,
                           "language": lang, "extra": extra.strip()})
                st.session_state["wizard_step"] = 3
                st.rerun()

    # ── Schritt 3: Design ──
    elif step == 3:
        st.markdown("#### 🎨 Design & Stil")
        from src.pptx_builder import THEMES
        theme_choice = st.selectbox("Farbthema",
                                    list(THEMES.keys()),
                                    index=(list(THEMES.keys()).index(wd.get("theme","Klinik (Blau-Weiß)")) if wd.get("theme","Klinik (Blau-Weiß)") in THEMES else 0))
        tone = st.radio("Ton der Präsentation",
                        ["Sachlich & professionell", "Lebendig & enthusiastisch",
                         "Simpel & klar", "Akademisch & detailliert"],
                        horizontal=False,
                        index=["Sachlich & professionell", "Lebendig & enthusiastisch",
                               "Simpel & klar", "Akademisch & detailliert"].index(
                            wd.get("tone", "Sachlich & professionell")))
        author = st.text_input("Autor / Ersteller (für Titelfolie, optional)",
                               value=wd.get("author", ""))

        c1, c2, _ = st.columns([1, 1, 2])
        with c1:
            if st.button("← Zurück", use_container_width=True):
                st.session_state["wizard_step"] = 2
                st.rerun()
        with c2:
            if st.button("Projekt erstellen ✓", type="primary", use_container_width=True):
                wd.update({"theme": theme_choice, "tone": tone, "author": author.strip()})
                _create_project(wd)

    # ── Schritt 4: Fertig ──
    elif step == 4:
        proj = st.session_state.get("newly_created_project")
        st.success(f"✅ Projekt **{proj['name']}** wurde erstellt!")
        st.markdown("""
        <div style="background:#f0fdf4;border:1px solid #86efac;border-radius:12px;
          padding:1.2rem 1.5rem;margin:1rem 0">
          <div style="font-weight:600;color:#14532d;margin-bottom:.5rem">
            🎉 Projekt bereit!</div>
          <div style="color:#166534;font-size:.9rem">
            Jetzt kannst du Quellen hochladen und die erste Präsentation generieren lassen.
          </div>
        </div>
        """, unsafe_allow_html=True)

        c1, c2 = st.columns(2)
        with c1:
            if st.button("📤 Quellen hochladen", type="primary", use_container_width=True):
                st.session_state["active_project"] = proj
                st.session_state["show_wizard"] = False
                st.session_state["wizard_step"] = 1
                st.session_state["wizard_data"] = {}
                st.session_state["editor_tab"] = "quellen"
                st.switch_page("pages/editor.py")
        with c2:
            if st.button("Zur Projektübersicht", use_container_width=True):
                st.session_state["show_wizard"] = False
                st.session_state["wizard_step"] = 1
                st.session_state["wizard_data"] = {}
                st.rerun()

    if step < 4:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("✕ Abbrechen", use_container_width=False):
            st.session_state["show_wizard"] = False
            st.session_state["wizard_step"] = 1
            st.session_state["wizard_data"] = {}
            st.rerun()


def _create_project(wd: dict):
    pid      = str(uuid.uuid4())[:8]
    projects = load_projects()
    proj = {
        "id":           pid,
        "name":         wd["name"],
        "topic":        wd.get("topic", ""),
        "audience":     wd.get("audience", ""),
        "goal":         wd.get("goal", ""),
        "slide_count":  wd.get("slide_count", 12),
        "language":     wd.get("language", "Deutsch"),
        "extra":        wd.get("extra", ""),
        "theme":        wd.get("theme", "Klinik (Blau-Weiß)"),
        "tone":         wd.get("tone", "Sachlich & professionell"),
        "author":       wd.get("author", ""),
        "created":      now_iso(),
        "presentation": {"slides": []},
    }
    projects.append(proj)
    if save_projects(projects):
        st.session_state["newly_created_project"] = proj
        st.session_state["wizard_step"] = 4
        st.rerun()
    else:
        st.error("Fehler beim Speichern des Projekts.")


# ════════════════════════════════════════════════════════════════
# HAUPTANSICHT: Projektübersicht
# ════════════════════════════════════════════════════════════════
if st.session_state["show_wizard"]:
    render_wizard()
else:
    col_hd, col_btn = st.columns([4, 1])
    with col_btn:
        if st.button("➕ Neues Projekt", type="primary", use_container_width=True):
            st.session_state["show_wizard"] = True
            st.session_state["wizard_step"] = 1
            st.session_state["wizard_data"] = {}
            st.rerun()

    projects = load_projects()

    if not projects:
        st.markdown("""
        <div style="text-align:center;padding:3rem;color:#94a3b8">
          <div style="font-size:3rem;margin-bottom:1rem">📁</div>
          <div style="font-size:1.1rem;font-weight:600;color:#64748b">Noch keine Projekte</div>
          <div style="margin-top:.5rem">Erstelle dein erstes Projekt mit dem Button oben.</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"**{len(projects)} Projekt{'e' if len(projects) != 1 else ''}**")
        st.divider()

        for p in projects[::-1]:
            slide_count = len(p.get("presentation", {}).get("slides", []))
            with st.container():
                col1, col2, col3, col4 = st.columns([4, 2, 2, 2])
                with col1:
                    active = st.session_state.get("active_project", {})
                    is_active = active.get("id") == p["id"]
                    badge = '<span style="background:#dbeafe;color:#1d4ed8;border-radius:20px;padding:1px 8px;font-size:.72rem;font-weight:600">Aktiv</span> ' if is_active else ""
                    st.markdown(
                        f"{badge}**{p['name']}**  "
                        f"<span style='color:#64748b;font-size:.85rem'> · {p.get('topic','')}</span>",
                        unsafe_allow_html=True
                    )
                    st.caption(f"📊 {slide_count} Folien · 👥 {p.get('audience','–')} · 📅 {p.get('created','')[:10]}")
                with col2:
                    st.caption(f"🎨 {p.get('theme','–')[:20]}")
                with col3:
                    if st.button("✏️ Bearbeiten", key=f"edit_{p['id']}", use_container_width=True):
                        # Aktuell gespeicherten Stand aus Projekten laden
                        all_projs = load_projects()
                        fresh = next((x for x in all_projs if x["id"] == p["id"]), p)
                        st.session_state["active_project"] = fresh
                        st.switch_page("pages/editor.py")
                with col4:
                    if st.button("🗑️ Löschen", key=f"del_{p['id']}", use_container_width=True):
                        st.session_state[f"confirm_del_{p['id']}"] = True
                        st.rerun()

                if st.session_state.get(f"confirm_del_{p['id']}"):
                    st.warning(f"Projekt **{p['name']}** wirklich löschen?")
                    cy, cn = st.columns(2)
                    with cy:
                        if st.button("✓ Ja, löschen", key=f"yes_{p['id']}", type="primary"):
                            projects = [x for x in load_projects() if x["id"] != p["id"]]
                            save_projects(projects)
                            if st.session_state.get("active_project", {}).get("id") == p["id"]:
                                st.session_state.pop("active_project", None)
                            st.session_state.pop(f"confirm_del_{p['id']}", None)
                            st.rerun()
                    with cn:
                        if st.button("✕ Nein", key=f"no_{p['id']}"):
                            st.session_state.pop(f"confirm_del_{p['id']}", None)
                            st.rerun()

                st.markdown("<hr style='margin:.6rem 0;border-color:#f1f5f9'>", unsafe_allow_html=True)
