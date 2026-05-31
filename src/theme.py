"""Design-System für PräsentiX."""
from __future__ import annotations
import streamlit as st


def apply_theme() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def page_header(title: str, subtitle: str = "", icon: str = "") -> None:
    sub_html = f'<div style="color:#475569;font-size:.9rem;margin-top:.25rem;line-height:1.5">{subtitle}</div>' if subtitle else ""
    st.markdown(f"""
    <div style="margin-bottom:1.5rem;padding-bottom:.8rem;border-bottom:2px solid #e2e8f0">
      <div style="font-family:'Fraunces',serif;font-size:1.75rem;font-weight:700;
        color:#0f172a;letter-spacing:-.02em">{icon} {title}</div>
      {sub_html}
    </div>""", unsafe_allow_html=True)


_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=DM+Sans:wght@400;500;600&display=swap');

/* ── GRUNDFARBEN ── */
:root {
  --bg:      #f1f5f9;
  --surface: #ffffff;
  --border:  #cbd5e1;
  --text:    #0f172a;
  --muted:   #475569;
  --accent:  #2563eb;
  --accent-h:#1d4ed8;
}

html, body, [data-testid="stAppViewContainer"] {
  font-family: 'DM Sans', sans-serif !important;
  background: var(--bg) !important;
  color: var(--text) !important;
}
.main .block-container {
  padding-top: 1.8rem !important;
  max-width: 1200px !important;
}

/* ── ALLE TEXTELEMENTE DUNKEL ── */
p, li, div, span, label {
  color: var(--text) !important;
}
h1, h2, h3, h4, h5 {
  color: #0f172a !important;
  font-family: 'Fraunces', serif !important;
}

/* ── INPUTS: schwarz auf weiß ── */
input,
textarea,
[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea,
.stTextInput input,
.stTextArea textarea {
  color: #0f172a !important;
  background: #ffffff !important;
  -webkit-text-fill-color: #0f172a !important;
  caret-color: #0f172a !important;
  border: 1.5px solid var(--border) !important;
  border-radius: 8px !important;
}
input::placeholder, textarea::placeholder {
  color: #94a3b8 !important;
  -webkit-text-fill-color: #94a3b8 !important;
}

/* Input-Label */
.stTextInput > label,
.stTextArea > label,
[data-testid="stTextInput"] label,
[data-testid="stTextArea"] label {
  color: #334155 !important;
  font-weight: 600 !important;
  font-size: .88rem !important;
}

/* Input-Wrapper */
[data-baseweb="input"],
[data-baseweb="textarea"],
[data-testid="stTextInput"] > div > div,
[data-testid="stTextArea"] > div > div {
  background: #ffffff !important;
}

/* Focus */
.stTextInput input:focus,
.stTextArea textarea:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px rgba(37,99,235,.15) !important;
  outline: none !important;
}

/* ── SELECTBOX ── */
[data-testid="stSelectbox"] label {
  color: #334155 !important;
  font-weight: 600 !important;
  font-size: .88rem !important;
}
[data-baseweb="select"] > div {
  background: #ffffff !important;
  border: 1.5px solid var(--border) !important;
  border-radius: 8px !important;
}
[data-baseweb="select"] span,
[data-baseweb="select"] div {
  color: #0f172a !important;
  background: transparent !important;
}

/* ── RADIO ── */
[data-testid="stRadio"] label,
[data-testid="stRadio"] span,
[data-testid="stRadio"] p {
  color: #1e293b !important;
}
[data-testid="stRadio"] > label {
  color: #334155 !important;
  font-weight: 600 !important;
}

/* ── SLIDER ── */
[data-testid="stSlider"] label,
[data-testid="stSlider"] p,
[data-testid="stSlider"] span {
  color: #334155 !important;
}

/* ── BUTTONS ── */
.stButton > button {
  font-family: 'DM Sans', sans-serif !important;
  font-weight: 600 !important;
  border-radius: 8px !important;
  border: 1.5px solid var(--border) !important;
  background: var(--surface) !important;
  color: #1e293b !important;
  transition: all .15s ease !important;
  padding: .45rem 1rem !important;
}
.stButton > button p,
.stButton > button span,
.stButton > button div {
  color: inherit !important;
}
.stButton > button:hover {
  background: #f8fafc !important;
  border-color: #94a3b8 !important;
  transform: translateY(-1px) !important;
  box-shadow: 0 2px 8px rgba(0,0,0,.1) !important;
}
.stButton > button[kind="primary"] {
  background: var(--accent) !important;
  color: #ffffff !important;
  border-color: var(--accent) !important;
}
.stButton > button[kind="primary"]:hover {
  background: var(--accent-h) !important;
}
.stButton > button[kind="primary"] p,
.stButton > button[kind="primary"] span {
  color: #ffffff !important;
}

/* ── TABS ── */
.stTabs [data-baseweb="tab-list"] {
  background: #e2e8f0 !important;
  border-radius: 10px !important;
  padding: 3px !important;
  gap: 2px !important;
}
.stTabs [data-baseweb="tab"] {
  border-radius: 7px !important;
  color: #475569 !important;
  font-weight: 500 !important;
}
.stTabs [data-baseweb="tab"] p,
.stTabs [data-baseweb="tab"] span {
  color: #475569 !important;
}
.stTabs [aria-selected="true"] {
  background: #ffffff !important;
  box-shadow: 0 1px 4px rgba(0,0,0,.1) !important;
}
.stTabs [aria-selected="true"] p,
.stTabs [aria-selected="true"] span {
  color: #0f172a !important;
  font-weight: 600 !important;
}

/* ── EXPANDER ── */
[data-testid="stExpander"] {
  border: 1.5px solid var(--border) !important;
  border-radius: 10px !important;
  background: var(--surface) !important;
}
[data-testid="stExpander"] summary {
  color: #1e293b !important;
  font-weight: 600 !important;
}
[data-testid="stExpander"] summary span,
[data-testid="stExpander"] summary p {
  color: #1e293b !important;
}

/* ── METRICS ── */
[data-testid="stMetric"] {
  background: var(--surface) !important;
  border: 1.5px solid var(--border) !important;
  border-radius: 10px !important;
  padding: .8rem 1rem !important;
}
[data-testid="stMetricValue"] { color: #0f172a !important; font-weight: 700 !important; }
[data-testid="stMetricLabel"] { color: #475569 !important; }

/* ── CAPTION ── */
.stCaption, [data-testid="stCaptionContainer"] p {
  color: #64748b !important;
}

/* ── ALERTS ── */
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
  color: inherit !important;
}

/* ── FILE UPLOADER ── */
[data-testid="stFileUploader"] {
  background: var(--surface) !important;
  border: 2px dashed var(--border) !important;
  border-radius: 10px !important;
}
[data-testid="stFileUploader"] span,
[data-testid="stFileUploader"] p {
  color: #475569 !important;
}

/* ── SIDEBAR ── */
[data-testid="stSidebar"] {
  background: linear-gradient(175deg, #0f172a 0%, #1e293b 100%) !important;
  border-right: 1px solid rgba(255,255,255,.08) !important;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] div,
[data-testid="stSidebar"] label {
  color: rgba(255,255,255,.88) !important;
}
[data-testid="stSidebar"] .stButton > button {
  background: rgba(255,255,255,.08) !important;
  border-color: rgba(255,255,255,.15) !important;
  color: rgba(255,255,255,.9) !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
  background: rgba(255,255,255,.15) !important;
}
[data-testid="stSidebar"] .stButton > button p,
[data-testid="stSidebar"] .stButton > button span {
  color: rgba(255,255,255,.9) !important;
}

/* ── PROGRESS BAR ── */
[data-testid="stProgressBar"] > div > div {
  background: var(--accent) !important;
}

/* ── CHAT INPUT ── */
[data-testid="stChatInput"] textarea {
  color: #0f172a !important;
  -webkit-text-fill-color: #0f172a !important;
  background: #ffffff !important;
}

/* ── DIVIDER ── */
hr { border-color: var(--border) !important; }

@keyframes fadeUp {
  from { opacity:0; transform:translateY(8px); }
  to   { opacity:1; transform:translateY(0); }
}
.main .block-container > div { animation: fadeUp .25s ease both; }
</style>
"""
