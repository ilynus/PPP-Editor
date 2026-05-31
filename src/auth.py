"""Auth-Stub – Login deaktiviert, single-user Modus."""
import streamlit as st

def require_login() -> dict:
    return {"username": "user", "display_name": "Mutter", "role": "admin"}

def logout():
    st.rerun()

def is_admin() -> bool:
    return True
