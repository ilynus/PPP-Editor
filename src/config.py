"""Zentrale Konfiguration: Modelle, Pfade, Limits."""
from __future__ import annotations
import streamlit as st

# --- Claude Modelle ---
MODEL_DEFAULT = "claude-sonnet-4-6"
MODEL_FAST    = "claude-haiku-4-5-20251001"

MAX_TOKENS_OUT      = 4096
MAX_TOKENS_OUT_LONG = 8192

# --- Datei-Limits ---
MAX_MATERIAL_CHARS = 200_000
MAX_UPLOAD_MB      = 50


# ================================================================ #
#  PFAD-SYSTEM (GitHub-Daten-Repo)
#
#  users/
#    _registry.json
#    {username}/
#      projects.json          ← Projektliste
#      projects/
#        {project_id}/
#          meta.json          ← Projektmetadaten + Wizard-Antworten
#          materials.json     ← Hochgeladene Quellen
#          presentation.json  ← Aktueller Präsentationsaufbau (Folien)
# ================================================================ #

def _current_username() -> str:
    user = st.session_state.get("auth_user")
    if user:
        return user["username"]
    try:
        return st.secrets.get("USER_ID", "default")
    except Exception:
        return "default"


def personal_path(*parts: str) -> str:
    return "/".join(["users", _current_username(), *parts])


def project_path(project_id: str, *parts: str) -> str:
    return personal_path("projects", project_id, *parts)


PATH_PROJECTS   = lambda: personal_path("projects.json")
PATH_PROJ_META  = lambda pid: project_path(pid, "meta.json")
PATH_PROJ_MATS  = lambda pid: project_path(pid, "materials.json")
PATH_PROJ_PRES  = lambda pid: project_path(pid, "presentation.json")
PATH_PROFILE    = lambda: personal_path("profile.json")


def get_secret(key: str, default: str | None = None) -> str | None:
    try:
        return st.secrets[key]
    except (KeyError, FileNotFoundError):
        if default is not None:
            return default
        st.error(f"⚠️ Secret `{key}` fehlt in `.streamlit/secrets.toml`.")
        st.stop()
