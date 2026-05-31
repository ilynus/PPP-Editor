"""GitHub als Datenbank – JSON lesen/schreiben."""
from __future__ import annotations

import json
import datetime
from typing import Any

import streamlit as st
from github import Github, GithubException, UnknownObjectException
from github.Repository import Repository

from src.config import get_secret


@st.cache_resource(show_spinner=False)
def _get_repo() -> Repository:
    token     = get_secret("GITHUB_TOKEN")
    repo_name = get_secret("GITHUB_DATA_REPO")
    gh = Github(token)
    try:
        return gh.get_repo(repo_name)
    except GithubException as e:
        st.error(f"❌ Daten-Repo `{repo_name}` nicht erreichbar.\n\n`{e}`")
        st.stop()


def _branch() -> str:
    return get_secret("GITHUB_DATA_BRANCH", "main") or "main"


def now_iso() -> str:
    return datetime.datetime.utcnow().isoformat() + "Z"


def read_json(path: str, default: Any = None, force_fresh: bool = False) -> Any:
    """Liest JSON aus GitHub.
    
    force_fresh=True umgeht den Session-Cache (wichtig für Auth).
    """
    cache_key = f"_gh_cache::{path}"
    
    if not force_fresh and cache_key in st.session_state:
        return st.session_state[cache_key]

    repo = _get_repo()
    try:
        f    = repo.get_contents(path, ref=_branch())
        data = json.loads(f.decoded_content.decode("utf-8"))
        st.session_state[cache_key]            = data
        st.session_state[f"_gh_sha::{path}"]  = f.sha
        return data
    except UnknownObjectException:
        return default
    except GithubException as e:
        st.warning(f"GitHub-Lesefehler ({path}): {e}")
        return default


def write_json(path: str, data: Any, commit_msg: str | None = None) -> bool:
    repo    = _get_repo()
    content = json.dumps(data, ensure_ascii=False, indent=2)
    msg     = commit_msg or f"update {path}"
    sha_key = f"_gh_sha::{path}"

    try:
        # SHA immer frisch vom Server holen beim Schreiben
        existing_sha = None
        try:
            f = repo.get_contents(path, ref=_branch())
            existing_sha = f.sha
        except UnknownObjectException:
            existing_sha = None

        if existing_sha:
            repo.update_file(path, msg, content, existing_sha, branch=_branch())
        else:
            repo.create_file(path, msg, content, branch=_branch())

        # Cache invalidieren
        st.session_state.pop(f"_gh_cache::{path}", None)
        st.session_state.pop(sha_key, None)
        return True
    except GithubException as e:
        st.error(f"GitHub-Schreibfehler ({path}): {e}")
        return False


def delete_file(path: str, commit_msg: str | None = None) -> bool:
    repo = _get_repo()
    msg  = commit_msg or f"delete {path}"
    try:
        f = repo.get_contents(path, ref=_branch())
        repo.delete_file(path, msg, f.sha, branch=_branch())
        st.session_state.pop(f"_gh_cache::{path}", None)
        st.session_state.pop(f"_gh_sha::{path}", None)
        return True
    except UnknownObjectException:
        return True
    except GithubException as e:
        st.error(f"GitHub-Löschfehler ({path}): {e}")
        return False
