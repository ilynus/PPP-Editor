# ✦ PräsentiX — KI-gestützter PowerPoint-Generator

Eine Streamlit-App, die es ermöglicht, professionelle PowerPoint-Präsentationen
aus eigenen Quellen (PDF, DOCX, TXT) mit KI-Unterstützung zu erstellen.

---

## 🚀 Features

- **Projekt-Wizard**: Kurze Befragung (Thema, Ziel, Zielgruppe, Design) → maßgeschneiderte Präsentation
- **Quellen-Upload**: PDF, DOCX, TXT, MD — die KI schöpft **ausschließlich** aus diesen Quellen
- **KI-Generierung**: Automatischer Aufbau + Inhaltsgenerierung mit Claude
- **Interaktive Vorschau**: Alle Folien als visuelle Vorschau mit Inline-Bearbeitung
- **KI-Chat**: Verbesserungen per natürlicher Sprache ("Mache Folie 3 kürzer")
- **Mehrere Projekte**: Jedes Projekt hat eigene Quellen und Einstellungen
- **5 Farbthemen**: Professionell, Modern, Elegant, Warm, Minimal
- **Download als .pptx**: Fertige Datei für PowerPoint, LibreOffice oder Google Slides

---

## 📦 Setup

### 1. Voraussetzungen

```bash
Python 3.11+
pip install -r requirements.txt
```

### 2. GitHub-Repository für Daten

Erstelle ein **privates** GitHub-Repository (z.B. `meinname/praesentation-daten`).
Dieses Repo wird als Datenbank für alle Projekte, Quellen und Präsentationen genutzt.

### 3. Secrets konfigurieren

Kopiere `.streamlit/secrets.toml.example` nach `.streamlit/secrets.toml`:

```toml
ANTHROPIC_API_KEY = "sk-ant-..."        # von console.anthropic.com
GITHUB_TOKEN      = "ghp_..."           # GitHub Personal Access Token (repo-Rechte)
GITHUB_DATA_REPO  = "meinname/praesentation-daten"
GITHUB_DATA_BRANCH = "main"
```

**GitHub Token erstellen:**
1. GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens
2. Repository-Zugriff: dein Daten-Repo
3. Permissions: Contents → Read and write

### 4. App starten

```bash
streamlit run app.py
```

---

## 🗂️ App-Struktur

```
pptx-editor/
├── app.py                    # Einstiegspunkt + Navigation
├── requirements.txt
├── pages/
│   ├── home.py               # Übersicht + Schnellstart
│   ├── projekte.py           # Projekt-Verwaltung + Wizard
│   ├── editor.py             # Haupteditor (Quellen, Generieren, Vorschau, Download)
│   └── einstellungen.py      # Profil + Info
└── src/
    ├── auth.py               # Login / Registrierung (bcrypt)
    ├── config.py             # Modelle, Pfade, Limits
    ├── github_db.py          # GitHub als JSON-Datenbank
    ├── document_loader.py    # Text aus PDF/DOCX/TXT extrahieren
    ├── llm.py                # Claude API Wrapper
    ├── pptx_builder.py       # python-pptx Foliengenerierung
    └── theme.py              # CSS Design-System
```

---

## 🔄 Workflow

```
1. Projekt erstellen (Wizard)
   → Name, Thema, Zielgruppe, Ziel, Folienanzahl, Sprache, Design

2. Quellen hochladen (Tab: Quellen)
   → PDF, DOCX, TXT, MD — beliebig viele

3. Aufbau generieren (Tab: Generieren)
   → KI analysiert Quellen und schlägt Gliederung vor
   → Gliederung prüfen und anpassen

4. Inhalt generieren
   → KI füllt jede Folie mit Inhalt aus den Quellen

5. Verfeinern per Chat
   → "Mache Folie 5 detaillierter"
   → "Füge ein Kapitel über X hinzu"
   → Präsentation wird live aktualisiert

6. Herunterladen (Tab: Download)
   → .pptx für PowerPoint / Google Slides
```

---

## 🎨 Farbthemen

| Theme | Stil |
|-------|------|
| Professionell (Blau) | Navy + Weiß, für Business |
| Modern (Dunkel) | Dunkles Slate + Teal |
| Elegant (Grün) | Waldgrün + Cremeweiß |
| Warm (Terrakotta) | Orange-Rot, lebendig |
| Hell & Klar (Minimal) | Weiß + Indigo, clean |

---

## 📊 Folientypen

| Typ | Beschreibung |
|-----|-------------|
| `title` | Titelfolie (groß, farbiger Hintergrund) |
| `section` | Kapitelüberschrift |
| `content` | Standardfolie mit Text |
| `bullet` | Folie mit Stichpunkten |
| `two_col` | Zweisp Zweispaltige Folie |
| `closing` | Abschlussfolie |

---

## 🔐 Authentifizierung

- Erster Nutzer wird automatisch **Admin**
- Weitere Nutzer können sich selbst registrieren (Rolle: `user`)
- Passwörter werden mit **bcrypt** gehasht
- Jeder Nutzer hat eigene Projekte und Daten

---

## 💡 Tipps

- **Mehrere Quellen** = bessere Präsentationen. Lade alle relevanten Dokumente hoch.
- Der **KI-Chat** ist sehr mächtig: "Überarbeite die gesamte Präsentation formeller"
- Nutze **Sprechernotizen** — sie werden automatisch generiert und in der PPTX gespeichert
- Das **Farbthema** kann jederzeit geändert werden, auch vor dem Download
