"""Student Login page for CampusFind."""
import streamlit as st

from utils.api import api_login, extract_error_message
from utils.auth import (
    get_current_user,
    init_auth_state,
    is_authenticated,
    render_auth_sidebar,
    set_auth_session,
)

st.set_page_config(
    page_title="Login | CampusFind",
    page_icon="🔐",
    layout="centered",
)


def main() -> None:
    """Render the CampusFind student login page."""
    init_auth_state()
    render_auth_sidebar()

    st.badge("STUDENT PORTAL", icon="🔐", color="blue")
    st.title("🔐 Student Login")
    st.caption("Sign in with your college email and password to report or manage items.")
    st.divider()

    if is_authenticated():
        user = get_current_user() or {}
        st.success(f"You are already logged in as **{user.get('full_name')}** ({user.get('email')}).")
        st.page_link("app.py", label="Go to Home", icon="🏠")
        return

    with st.form("student_login_form"):
        email = st.text_input("College Email", placeholder="student@college.edu")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        submitted = st.form_submit_button("Login", type="primary", use_container_width=True)

    if submitted:
        if not email.strip() or not password:
            st.error("Please enter both your college email and password.")
            return

        with st.spinner("Authenticating..."):
            result = api_login(email=email.strip(), password=password)

        if result["ok"]:
            payload = result["data"]
            set_auth_session(token=payload["token"], user=payload["user"])
            st.success("Login successful! Redirecting session...")
            st.rerun()
        else:
            st.error(extract_error_message(result["data"], "Invalid login credentials."))

    st.divider()
    st.write("New to CampusFind?")
    st.page_link("pages/2_Register.py", label="Register a new student account", icon="📝")


if __name__ == "__main__":
    main()
