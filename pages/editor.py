"""Editor – Quellen hochladen, Präsentation generieren, Vorschau, Download."""
from __future__ import annotations
import json, uuid, re, time
import streamlit as st
from src.auth import require_login
from src.config import PATH_PROJECTS, PATH_PROJ_MATS
from src.github_db import read_json, write_json, now_iso
from src.document_loader import extract_text
from src.llm import chat_stream, chat_complete, _try_parse_json
from src.pptx_builder import build_pptx, THEMES
from src.theme import apply_theme, page_header
import anthropic

apply_theme()
user  = require_login()
uname = user["username"]

if "active_project" not in st.session_state:
    page_header("Editor", "Kein Projekt ausgewählt", "✏️")
    st.info("Bitte zuerst ein Projekt auswählen oder erstellen.")
    if st.button("→ Zu den Projekten", type="primary"):
        st.switch_page("pages/projekte.py")
    st.stop()

proj = st.session_state["active_project"]
pid  = proj["id"]

# Theme-Migration: alten Namen auf neuen mappen falls nötig
_THEME_MIGRATION = {
    "Professionell (Blau)":  "Schön Klinik",
    "Modern (Dunkel)":       "Modern (Dunkel-Teal)",
    "Elegant (Grün)":        "Natur & Gesundheit (Grün)",
    "Warm (Terrakotta)":     "Corporate (Grau-Orange)",
    "Hell & Klar (Minimal)": "Wissenschaft (Dunkelblau-Gold)",
    "Klinik (Blau-Weiß)":   "Klinik (Blau-Weiß)",  # bleibt
}
if proj.get("theme") not in THEMES:
    old_theme = proj.get("theme", "")
    proj["theme"] = _THEME_MIGRATION.get(old_theme, list(THEMES.keys())[0])
    st.session_state["active_project"] = proj

page_header(f"{proj['name']}", f"Thema: {proj.get('topic','–')} · Ziel: {proj.get('goal','–')[:60]}", "✏️")


# ── Hilfsfunktionen ───────────────────────────────────────────
def load_projects():
    return read_json(PATH_PROJECTS(), default=[]) or []

def save_project(updated_proj: dict):
    projects = load_projects()
    updated  = [updated_proj if p["id"] == updated_proj["id"] else p for p in projects]
    write_json(PATH_PROJECTS(), updated, commit_msg=f"update project {updated_proj['name']}")
    st.session_state["active_project"] = updated_proj

def load_materials():
    return read_json(PATH_PROJ_MATS(pid), default=[]) or []

def save_materials(mats):
    write_json(PATH_PROJ_MATS(pid), mats, commit_msg=f"update materials {pid}")

def get_slides():
    return proj.get("presentation", {}).get("slides", [])

def save_slides(slides):
    updated = dict(proj)
    updated["presentation"] = {"slides": slides, "updated": now_iso()}
    save_project(updated)

def get_client():
    from src.config import get_secret
    return anthropic.Anthropic(api_key=get_secret("ANTHROPIC_API_KEY"))


# ── Generierungs-Helfer ───────────────────────────────────────
def _mat_context_short(materials, max_chars=3000):
    return "\n\n".join(f"=== {m['name']} ===\n{m['text'][:max_chars]}" for m in materials)

def _mat_context_full(materials, max_total=70000):
    texts = []
    per   = max_total // max(len(materials), 1)
    for m in materials:
        texts.append(f"=== {m['name']} ===\n{m['text'][:per]}")
    return "\n\n".join(texts)

def _call_claude(system: str, user_msg: str, max_tokens=4096) -> str:
    """Direkter API-Call ohne Streamlit-Cache – robust für lange Calls."""
    client = get_client()
    msg = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user_msg}],
    )
    return msg.content[0].text

def _generate_outline(proj, materials) -> list[dict] | None:
    """Schritt 1: Gliederung generieren."""
    system = (
        "Du bist ein PowerPoint-Experte. Antworte NUR mit validem JSON-Array. "
        "Kein Text davor oder danach. Beginne direkt mit [. "
        "Verwende in allen Texten KEINE Emojis oder Sonderzeichen wie 🔴 🟢 ✅ ⚠️."
    )
    prompt = f"""Erstelle eine optimale Präsentationsgliederung als JSON-Array.

Projektinfos:
- Thema: {proj.get('topic','')}
- Zielgruppe: {proj.get('audience','')}
- Ziel: {proj.get('goal','')}
- Folienanzahl: ca. {proj.get('slide_count',12)}
- Sprache: {proj.get('language','Deutsch')}
- Ton: {proj.get('tone','Sachlich & professionell')}
- Hinweise: {proj.get('extra','')}

Quellen (Auszüge):
{_mat_context_short(materials)}

Jede Folie im Array hat diese Felder:
- "type": "title" | "section" | "content" | "bullet" | "two_col" | "closing"
- "title": Folientitel (String)
- "content": kurze Inhaltsbeschreibung (String)
- "speaker_notes": "" (leer, wird später befüllt)

Regeln:
- Erste Folie: type="title"
- Letzte Folie: type="closing"
- Kapiteltrennungen: type="section"
- Antworte NUR mit dem JSON-Array, beginnend mit ["""

    raw = _call_claude(system, prompt, max_tokens=3000)
    return _try_parse_json(raw)

def _fill_slide_content(slide: dict, proj: dict, mat_context: str, slide_num: int, total: int) -> dict:
    """Füllt eine einzelne Folie mit konkretem, ausgeführtem Inhalt."""
    slide_type = slide.get("type", "content")
    lang       = proj.get("language", "Deutsch")
    tone       = proj.get("tone", "Sachlich & professionell")

    # Typ-spezifische JSON-Felder und Beispiele
    type_specs = {
        "title": {
            "fields": '"content": "Untertitel/Thema in 1 Satz"',
            "example": '"content": "Supportive Maßnahmen und Lebensqualität bei Mamma-Ca"'
        },
        "section": {
            "fields": '"content": "Ein einleitender Satz was dieses Kapitel behandelt"',
            "example": '"content": "Dieser Abschnitt gibt einen Überblick über evidenzbasierte Methoden"'
        },
        "content": {
            "fields": '"content": "3-5 vollständige, informative Sätze mit konkreten Fakten aus den Quellen"',
            "example": '"content": "Akupunktur kann bei Hot Flashes signifikant helfen (AGO +/++). Studien zeigen eine Reduktion der Häufigkeit um bis zu 40%. Die Behandlung erfolgt in wöchentlichen Sitzungen über 8-12 Wochen."'
        },
        "bullet": {
            "fields": '"bullets": ["Stichpunkt 1 mit konkretem Inhalt", "Stichpunkt 2", ...] (5-7 Punkte), "content": ""',
            "example": '"bullets": ["MBSR reduziert Angst und Schlafstörungen (Evidenzgrad A)", "Yoga verbessert Fatigue nachweislich", "Akupunktur bei Hot Flashes wirksam (AGO +/++)"]'
        },
        "two_col": {
            "fields": '"content": "Linke Spalte: 3-4 Sätze ODER Punkte getrennt durch | (pipe)", "right": "Rechte Spalte: 3-4 Sätze ODER Punkte getrennt durch |"',
            "example": '"content": "Konzept: Kombination aus konventioneller Onkologie und evidenzbasierter Komplementärmedizin | Ziel: Lebensqualität steigern und Nebenwirkungen reduzieren", "right": "Methoden: Akupunktur, Yoga, MBSR | Nicht: Alternativmedizin ohne Evidenz"'
        },
        "closing": {
            "fields": '"content": "Zusammenfassung in 2-3 Sätzen und/oder Kontaktinfo"',
            "example": '"content": "Integrative Onkologie verbessert nachweislich die Lebensqualität. Evidenzbasierte Methoden wie MBSR, Akupunktur und Yoga sind fester Bestandteil der modernen Krebstherapie."'
        },
    }
    spec = type_specs.get(slide_type, type_specs["content"])

    system = (
        "Du bist ein PowerPoint-Experte. Schreibe FERTIGE, AUSGEFÜHRTE Inhalte – KEINE Anweisungen, "
        "KEINE Platzhalter, KEINE Beschreibungen was geschrieben werden soll. "
        "Schreibe den tatsächlichen Text direkt. "
        "WICHTIG: Verwende KEINE Emojis. Kein 🔴, 🟢, ✅, ⚠️ oder andere Sonderzeichen. "
        "Nur reinen Text ohne Sonderzeichen. "
        "Antworte NUR mit einem JSON-Objekt. Beginne direkt mit {{."
    )

    prompt = f"""Schreibe den KONKRETEN INHALT für diese Folie. Nutze ausschließlich die gegebenen Quellen.

FOLIE {slide_num}/{total}:
- Typ: {slide_type}
- Titel: {slide.get("title", "")}
- Thema laut Gliederung: {slide.get("content", "")}

SPRACHE: {lang} | TON: {tone}

QUELLEN:
{mat_context[:14000]}

WICHTIG:
- Schreibe den ECHTEN TEXT, keine Anweisungen wie "Hier kommt..." oder "Beschreibe..."
- Schöpfe KONKRETE FAKTEN, Zahlen, Studienergebnisse aus den Quellen
- Kein Markdown, keine **Fettschrift**

Antworte mit GENAU diesem JSON-Format:
{{
  "type": "{slide_type}",
  "title": "{slide.get("title", "")}",
  {spec["fields"]},
  "speaker_notes": "2-3 Sätze Sprechernotizen mit Kontext"
}}

Beispiel für {slide_type}:
{{ "type": "{slide_type}", "title": "Beispieltitel", {spec["example"]}, "speaker_notes": "..." }}"""

    raw    = _call_claude(system, prompt, max_tokens=1200)
    result = _try_parse_json(raw)

    if result and isinstance(result, dict):
        result["type"]  = slide_type
        result["title"] = slide.get("title", result.get("title", ""))
        if "bullets" not in result:
            result["bullets"] = []
        if "right" not in result:
            result["right"] = ""
        if "speaker_notes" not in result:
            result["speaker_notes"] = ""
        if "content" not in result:
            result["content"] = ""
        return result

    # Fallback: einfacher Text-Call ohne JSON
    fallback_text = _call_claude(
        system=f"Schreibe auf {lang}. Nur Fließtext, kein JSON, kein Markdown.",
        user_msg=f"Schreibe 3-4 informative Sätze zum Thema '{slide.get('title','')}' basierend auf: {mat_context[:3000]}",
        max_tokens=400
    )
    slide["content"] = fallback_text.strip()
    return slide


# ── Tabs ─────────────────────────────────────────────────────
TAB_LABELS = ["📤 Quellen", "🤖 Generieren", "👁️ Vorschau", "⬇️ Download"]
TABS = st.tabs(TAB_LABELS)


# ════════════════════════════════════════════════════════════════
# TAB 1: QUELLEN
# ════════════════════════════════════════════════════════════════
with TABS[0]:
    st.markdown("#### 📤 Quellen hochladen")
    st.caption("Lade PDFs, DOCX, TXT oder MD Dateien hoch. Die KI schöpft ausschließlich aus diesen Quellen.")

    materials = load_materials()

    uploaded = st.file_uploader(
        "Dateien hochladen (PDF, DOCX, TXT, MD)",
        type=["pdf", "docx", "txt", "md"],
        accept_multiple_files=True,
        key="mat_uploader"
    )
    if uploaded:
        col_up, _ = st.columns([1, 3])
        with col_up:
            if st.button("➕ Alle hinzufügen", type="primary", use_container_width=True):
                added = 0
                errors = []
                for f in uploaded:
                    try:
                        name, text, pages = extract_text(f)
                        materials = [m for m in materials if m["name"] != name]
                        materials.append({
                            "id": str(uuid.uuid4())[:8], "name": name,
                            "text": text, "pages": pages,
                            "file_type": f.name.rsplit(".", 1)[-1].upper(),
                            "added": now_iso(),
                        })
                        added += 1
                    except ValueError as e:
                        errors.append(str(e))
                save_materials(materials)
                if added:
                    st.success(f"✅ {added} Datei(en) hinzugefügt.")
                for e in errors:
                    st.error(e)
                st.rerun()

    if materials:
        st.divider()
        st.markdown(f"**{len(materials)} Quelle(n):**")
        for i, m in enumerate(materials):
            with st.expander(f"📄 {m['name']} — {m.get('file_type','?')} · {m.get('pages',1)} Seiten"):
                st.text_area("Vorschau", value=m.get("text","")[:1200] + "...", height=120,
                             key=f"prev_{i}", disabled=True, label_visibility="collapsed")
                if st.button("🗑️ Entfernen", key=f"del_mat_{m['id']}"):
                    save_materials([x for x in materials if x["id"] != m["id"]])
                    st.rerun()
    else:
        st.info("📂 Noch keine Quellen hochgeladen.")


# ════════════════════════════════════════════════════════════════
# TAB 2: GENERIEREN
# ════════════════════════════════════════════════════════════════
with TABS[1]:
    materials = load_materials()
    st.markdown("#### 🤖 KI-Generierung")

    if not materials:
        st.warning("⚠️ Bitte zuerst im Tab **Quellen** Dateien hochladen.")
        st.stop()

    current_slides = get_slides()
    gen_state_key  = f"gen_state_{pid}"
    if gen_state_key not in st.session_state:
        st.session_state[gen_state_key] = "idle"  # idle | outline | filling | done | error

    gen_state = st.session_state[gen_state_key]

    # ── Schritt 1: Aufbau ─────────────────────────────────────
    st.markdown("---")
    st.markdown("##### 📋 Schritt 1 — Aufbau vorschlagen")

    if not current_slides:
        st.caption("Die KI liest deine Quellen und erstellt eine Gliederung.")
        if st.button("🔍 Aufbau vorschlagen", type="primary",
                     use_container_width=True, disabled=(gen_state != "idle")):
            st.session_state[gen_state_key] = "outline"
            st.rerun()
    else:
        st.success(f"✅ Aufbau vorhanden: {len(current_slides)} Folien")
        if st.button("🔄 Aufbau neu erstellen", use_container_width=True, disabled=(gen_state != "idle")):
            st.session_state[gen_state_key] = "outline"
            st.rerun()

    # ── Outline generieren ────────────────────────────────────
    if gen_state == "outline":
        progress_bar = st.progress(0, text="⏳ Analysiere Quellen...")
        status_box   = st.empty()
        try:
            status_box.info("🔍 KI liest Quellen und erstellt Gliederung...")
            progress_bar.progress(30, text="Gliederung wird erstellt...")
            outline = _generate_outline(proj, materials)
            if not outline or not isinstance(outline, list):
                raise ValueError("Kein gültiges JSON erhalten. Bitte erneut versuchen.")
            # Author in Titelfolie
            if outline[0].get("type") == "title":
                outline[0]["author"] = proj.get("author", "")
            progress_bar.progress(100, text="✅ Gliederung fertig!")
            status_box.success(f"✅ Gliederung mit {len(outline)} Folien erstellt!")
            save_slides(outline)
            st.session_state[gen_state_key] = "idle"
            time.sleep(0.5)
            st.rerun()
        except Exception as e:
            st.session_state[gen_state_key] = "idle"
            status_box.error(f"❌ Fehler: {e}")

    # ── Schritt 2: Aufbau anpassen ────────────────────────────
    if current_slides and gen_state == "idle":
        st.markdown("---")
        st.markdown("##### ✏️ Schritt 2 — Aufbau prüfen & anpassen")
        with st.expander("Gliederung bearbeiten", expanded=False):
            st.caption("Titel und Typen anpassen, Folien hinzufügen oder löschen.")
            slides_copy = list(current_slides)
            type_options = ["title", "section", "content", "bullet", "two_col", "closing"]
            for i, s in enumerate(slides_copy):
                c1, c2, c3, c4 = st.columns([1, 3, 3, 1])
                with c1:
                    new_type = st.selectbox("", type_options,
                        index=type_options.index(s.get("type","content")),
                        key=f"et_{i}", label_visibility="collapsed")
                with c2:
                    new_title = st.text_input("", value=s.get("title",""),
                        key=f"ett_{i}", label_visibility="collapsed")
                with c3:
                    new_note = st.text_input("", value=s.get("content",""),
                        key=f"etc_{i}", label_visibility="collapsed",
                        placeholder="Kurze Beschreibung...")
                with c4:
                    if st.button("🗑️", key=f"edel_{i}"):
                        slides_copy.pop(i)
                        save_slides(slides_copy)
                        st.rerun()
                slides_copy[i] = {**s, "type": new_type, "title": new_title, "content": new_note}

            ca, cb = st.columns(2)
            with ca:
                if st.button("💾 Speichern", use_container_width=True):
                    save_slides(slides_copy)
                    st.success("✅ Gespeichert!")
            with cb:
                if st.button("➕ Folie hinzufügen", use_container_width=True):
                    slides_copy.append({"type":"content","title":"Neue Folie","content":"","speaker_notes":"","bullets":[],"right":""})
                    save_slides(slides_copy)
                    st.rerun()

    # ── Schritt 3: Inhalt generieren ──────────────────────────
    if current_slides and gen_state == "idle":
        st.markdown("---")
        st.markdown("##### 🚀 Schritt 3 — Vollständigen Inhalt generieren")
        st.caption("Jede Folie wird einzeln und parallel mit Inhalt aus deinen Quellen befüllt.")

        custom_instr = st.text_area("Zusätzliche Anweisungen (optional)", height=70,
            placeholder="z.B. 'Fokus auf Nebenwirkungen', 'Kurze prägnante Texte', ...")

        if st.button("✨ Inhalt generieren", type="primary", use_container_width=True, disabled=(gen_state != "idle")):
            st.session_state[gen_state_key] = "filling"
            st.session_state[f"gen_instr_{pid}"] = custom_instr
            st.rerun()

    if gen_state == "filling":
        slides_to_fill = get_slides()
        total          = len(slides_to_fill)
        mat_ctx        = _mat_context_full(materials)

        # Zusätzliche Anweisung in mat_ctx einbauen
        extra_instr = st.session_state.get(f"gen_instr_{pid}", "")
        if extra_instr:
            mat_ctx = f"BESONDERE ANWEISUNG: {extra_instr}\n\n" + mat_ctx

        st.markdown("**⏳ Generierung läuft...**")
        progress_bar = st.progress(0, text="Starte...")
        status_area  = st.empty()
        results      = list(slides_to_fill)  # Kopie

        failed = []
        for i, slide in enumerate(slides_to_fill):
            pct  = int((i / total) * 100)
            prog_text = f"Folie {i+1}/{total}: **{slide.get('title','?')}**"
            progress_bar.progress(pct, text=prog_text)
            status_area.info(f"🖊️ Schreibe {prog_text}...")

            try:
                filled = _fill_slide_content(slide, proj, mat_ctx, i+1, total)
                results[i] = filled
            except Exception as e:
                failed.append(f"Folie {i+1} ({slide.get('title','?')}): {e}")
                # Original behalten

        progress_bar.progress(100, text="✅ Fertig!")
        save_slides(results)
        st.session_state[gen_state_key] = "idle"

        if failed:
            status_area.warning(f"⚠️ {len(failed)} Folie(n) konnten nicht befüllt werden:\n" + "\n".join(failed))
        else:
            status_area.success(f"✅ Alle {total} Folien erfolgreich befüllt!")
        time.sleep(0.8)
        st.rerun()

    # ── Schritt 4: Chat-Verbesserungen ────────────────────────
    if current_slides and gen_state == "idle":
        st.markdown("---")
        st.markdown("##### 💬 Schritt 4 — Verbessern per Chat")
        st.caption("Gib der KI Anweisungen zur Verbesserung.")

        chat_key = f"chat_{pid}"
        if chat_key not in st.session_state:
            st.session_state[chat_key] = []

        for msg in st.session_state[chat_key]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        user_input = st.chat_input("z.B. 'Folie 3 kürzer', 'Mehr Details zu Nebenwirkungen'...")
        if user_input:
            st.session_state[chat_key].append({"role": "user", "content": user_input})
            system = f"""Du bist ein PowerPoint-Experte. Helfe dabei, eine Präsentation zu verbessern.

Aktuelle Präsentation:
{json.dumps(get_slides(), ensure_ascii=False)[:8000]}

Quellen (Auszüge):
{_mat_context_short(materials, 2000)}

Sprache: {proj.get('language','Deutsch')}

Wenn der Nutzer Änderungen möchte: Erkläre kurz was du änderst, dann gib das VOLLSTÄNDIGE aktualisierte JSON-Array in einem ```json ... ``` Block aus.
Wenn nur eine Frage: Antworte normal ohne JSON."""

            with st.chat_message("assistant"):
                placeholder  = st.empty()
                full_response = ""
                for chunk in chat_stream(system, st.session_state[chat_key]):
                    full_response += chunk
                    placeholder.markdown(full_response + "▌")
                placeholder.markdown(full_response)

            st.session_state[chat_key].append({"role": "assistant", "content": full_response})

            json_match = re.search(r"```json\s*([\s\S]+?)\s*```", full_response)
            if json_match:
                new_slides = _try_parse_json(json_match.group(1))
                if isinstance(new_slides, list) and new_slides:
                    save_slides(new_slides)
                    st.success("✅ Präsentation aktualisiert!")
                    st.rerun()


# ════════════════════════════════════════════════════════════════
# TAB 3: VORSCHAU
# ════════════════════════════════════════════════════════════════
with TABS[2]:
    slides = get_slides()
    if not slides:
        st.info("Noch keine Folien. Bitte erst im Tab **Generieren** eine Präsentation erstellen.")
    else:
        st.markdown(f"#### 👁️ Vorschau — {len(slides)} Folien")
        theme_name = proj.get("theme", "Klinik (Blau-Weiß)")
        new_theme  = st.selectbox("Farbthema", list(THEMES.keys()),
                                  index=list(THEMES.keys()).index(theme_name) if theme_name in THEMES else 0, key="preview_theme")
        if new_theme != theme_name:
            updated = dict(proj); updated["theme"] = new_theme
            save_project(updated); theme_name = new_theme
        theme = THEMES[theme_name]

        for row_start in range(0, len(slides), 3):
            cols = st.columns(3)
            for col, (i, s) in zip(cols, [(row_start+j, sl) for j, sl in enumerate(slides[row_start:row_start+3])]):
                with col:
                    slide_type = s.get("type","content")
                    if slide_type == "title":
                        bg, tc = theme["bg_title"], theme["title_text"]
                    elif slide_type in ("section","closing"):
                        bg, tc = theme["bg_section"], theme["sec_text"]
                    else:
                        bg, tc = theme["bg_content"], theme["body_text"]

                    bullets = s.get("bullets",[])
                    if bullets:
                        body_html = "".join(
                            f'<div style="display:flex;gap:4px;margin-bottom:2px">'
                            f'<span style="color:#{theme["accent"]};font-weight:bold">•</span>'
                            f'<span>{b[:45]}</span></div>' for b in bullets[:4])
                    else:
                        body_html = f'<div>{s.get("content","")[:100]}</div>'

                    st.markdown(f"""
                    <div style="background:#{bg};border-radius:8px;padding:12px 14px;
                      border:1px solid #e2e8f0;min-height:90px;margin-bottom:4px;
                      box-shadow:0 1px 4px rgba(0,0,0,.07)">
                      <div style="font-size:.6rem;color:#{theme['accent']};font-weight:600;
                        margin-bottom:4px">#{i+1} {slide_type.upper()}</div>
                      <div style="font-size:.82rem;font-weight:700;color:#{tc};
                        line-height:1.3;margin-bottom:4px">{s.get('title','')[:50]}</div>
                      <div style="font-size:.68rem;color:#{tc};opacity:.8;line-height:1.4">
                        {body_html}</div>
                    </div>""", unsafe_allow_html=True)

                    with st.expander("✏️ Bearbeiten", expanded=False):
                        nt = st.text_input("Titel", value=s.get("title",""), key=f"pt_{i}")
                        nc = st.text_area("Inhalt", value=s.get("content",""), height=80, key=f"pc_{i}")
                        if s.get("type") == "bullet":
                            nb = st.text_area("Stichpunkte (1 pro Zeile)",
                                              value="\n".join(s.get("bullets",[])), height=80, key=f"pb_{i}")
                        if s.get("type") == "two_col":
                            nr = st.text_area("Rechte Spalte", value=s.get("right",""), height=80, key=f"pr_{i}")
                        if st.button("💾 Speichern", key=f"ps_{i}", use_container_width=True):
                            slides[i].update({"title": nt, "content": nc})
                            if s.get("type") == "bullet":
                                slides[i]["bullets"] = [b.strip() for b in nb.split("\n") if b.strip()]
                            if s.get("type") == "two_col":
                                slides[i]["right"] = nr
                            save_slides(slides)
                            st.success("✅"); st.rerun()


# ════════════════════════════════════════════════════════════════
# TAB 4: DOWNLOAD
# ════════════════════════════════════════════════════════════════
with TABS[3]:
    slides = get_slides()
    st.markdown("#### ⬇️ Präsentation herunterladen")

    if not slides:
        st.warning("Noch keine Folien vorhanden.")
    else:
        theme_name = proj.get("theme","Klinik (Blau-Weiß)")
        c1, c2 = st.columns(2)
        with c1:
            st.metric("Folien", len(slides))
            st.metric("Thema", proj.get("topic","–")[:30])
        with c2:
            for i, s in enumerate(slides):
                icon = {"title":"🏷️","section":"📌","content":"📄","bullet":"📋","two_col":"⬛","closing":"🏁"}.get(s.get("type","content"),"📄")
                st.caption(f"{icon} {i+1}. {s.get('title','')[:50]}")

        st.divider()
        dl_theme = st.selectbox("Farbthema", list(THEMES.keys()),
                                index=list(THEMES.keys()).index(theme_name) if theme_name in THEMES else 0, key="dl_theme")

        if st.button("🔨 PPTX erstellen", type="primary", use_container_width=True):
            with st.spinner("Erstelle PowerPoint-Datei..."):
                try:
                    pptx_bytes = build_pptx(slides, dl_theme)
                    st.session_state["pptx_bytes"]    = pptx_bytes
                    st.session_state["pptx_filename"] = f"{proj['name'].replace(' ','_')}.pptx"
                    st.success("✅ Bereit zum Download!")
                except Exception as e:
                    st.error(f"Fehler: {e}")

        if "pptx_bytes" in st.session_state:
            st.download_button(
                label="⬇️ PowerPoint herunterladen (.pptx)",
                data=st.session_state["pptx_bytes"],
                file_name=st.session_state.get("pptx_filename","praesentation.pptx"),
                mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                type="primary", use_container_width=True,
            )
            st.info("💡 Öffne die Datei in PowerPoint oder Google Slides.")
