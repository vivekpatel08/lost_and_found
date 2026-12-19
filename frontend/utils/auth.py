"""Streamlit session management and authentication helpers for CampusFind."""
from pathlib import Path
from typing import Any

import streamlit as st

from utils.api import API_BASE_URL, api_logout

LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.png"


def init_auth_state() -> None:
    """Ensure authentication keys exist in Streamlit session_state."""
    if "auth_token" not in st.session_state:
        st.session_state["auth_token"] = None
    if "current_user" not in st.session_state:
        st.session_state["current_user"] = None


def is_authenticated() -> bool:
    """Return True when a valid token and user profile exist in session state."""
    init_auth_state()
    return bool(st.session_state["auth_token"] and st.session_state["current_user"])


def get_auth_token() -> str | None:
    """Return the active DRF auth token or None."""
    init_auth_state()
    return st.session_state["auth_token"]


def get_current_user() -> dict[str, Any] | None:
    """Return the logged-in student's profile dict or None."""
    init_auth_state()
    return st.session_state["current_user"]


def set_auth_session(token: str, user: dict[str, Any]) -> None:
    """Persist token and student profile in Streamlit session_state."""
    st.session_state["auth_token"] = token
    st.session_state["current_user"] = user


def clear_auth_session() -> None:
    """Clear token and student profile from Streamlit session_state."""
    st.session_state["auth_token"] = None
    st.session_state["current_user"] = None


def logout_user() -> None:
    """Call backend logout API if a token exists, then clear local session state."""
    token = get_auth_token()
    if token:
        api_logout(token)
    clear_auth_session()


def require_auth() -> tuple[str, dict[str, Any]]:
    """Guard protected pages; halt rendering if the student is not signed in."""
    init_auth_state()
    if not is_authenticated():
        st.warning("Please log in to access this page.")
        col1, col2 = st.columns(2)
        with col1:
            st.page_link("pages/1_Login.py", label="Go to Student Login", icon="🔐")
        with col2:
            st.page_link("pages/2_Register.py", label="Create Student Account", icon="📝")
        st.stop()

    return st.session_state["auth_token"], st.session_state["current_user"]


def render_auth_sidebar() -> None:
    """Render CampusFind sidebar logo, branding, auth status, and navigation."""
    init_auth_state()
    if LOGO_PATH.exists():
        st.logo(str(LOGO_PATH), size="large")

    with st.sidebar:
        st.title("🔎 CampusFind")
        st.caption("Smart Campus Lost & Found")
        st.divider()

        if is_authenticated():
            user = get_current_user() or {}
            st.badge("ACTIVE STUDENT", icon="✅", color="green")
            st.markdown(f"### {user.get('full_name', 'Student')}")
            st.caption(user.get("email", ""))
            if user.get("contact_number"):
                st.caption(f"📞 {user['contact_number']}")
            st.divider()
            st.page_link("app.py", label="Home", icon="🏠")
            st.page_link("pages/3_Dashboard.py", label="Dashboard", icon="📊")
            st.page_link("pages/4_Report_Lost.py", label="Report Lost Item", icon="📢")
            st.page_link("pages/5_Report_Found.py", label="Report Found Item", icon="🤝")
            st.page_link("pages/6_All_Items.py", label="All Items & Search", icon="🗂️")
            st.page_link("pages/7_My_Reports.py", label="My Reports", icon="📝")
            st.divider()
            if st.button("Logout", type="primary", use_container_width=True):
                logout_user()
                st.rerun()
        else:
            st.badge("GUEST MODE", icon="🔒", color="orange")
            st.info("Sign in with your college email to report or browse items.")
            st.page_link("app.py", label="Home", icon="🏠")
            st.page_link("pages/1_Login.py", label="Student Login", icon="🔐")
            st.page_link("pages/2_Register.py", label="Student Register", icon="📝")

        st.divider()
        st.caption(f"API: `{API_BASE_URL}`")
