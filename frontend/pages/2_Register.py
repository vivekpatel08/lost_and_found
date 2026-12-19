"""Student Registration page for CampusFind."""
import streamlit as st

from utils.api import api_register, extract_error_message
from utils.auth import (
    get_current_user,
    init_auth_state,
    is_authenticated,
    render_auth_sidebar,
    set_auth_session,
)

st.set_page_config(
    page_title="Register | CampusFind",
    page_icon="📝",
    layout="centered",
)


def main() -> None:
    """Render the CampusFind student registration page."""
    init_auth_state()
    render_auth_sidebar()

    st.badge("NEW ACCOUNT", icon="📝", color="green")
    st.title("📝 Student Registration")
    st.caption("Create your CampusFind account to report lost or found belongings.")
    st.divider()

    if is_authenticated():
        user = get_current_user() or {}
        st.info(f"You are currently signed in as **{user.get('full_name')}**.")
        st.page_link("app.py", label="Go to Home", icon="🏠")
        return

    with st.form("student_register_form"):
        full_name = st.text_input("Student Name *", placeholder="e.g., Aarav Patel")
        email = st.text_input("College Email *", placeholder="e.g., aarav@college.edu")
        contact_number = st.text_input(
            "Contact Number (Optional)",
            placeholder="e.g., +91 9876543210",
        )
        col1, col2 = st.columns(2)
        with col1:
            password = st.text_input("Password *", type="password")
        with col2:
            confirm_password = st.text_input("Confirm Password *", type="password")

        submitted = st.form_submit_button(
            "Create Account",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        if not full_name.strip() or not email.strip() or not password or not confirm_password:
            st.error("Please fill in all required fields marked with *.")
            return
        if password != confirm_password:
            st.error("Password and Confirm Password do not match.")
            return

        with st.spinner("Creating your student account..."):
            result = api_register(
                full_name=full_name.strip(),
                email=email.strip(),
                password=password,
                confirm_password=confirm_password,
                contact_number=contact_number.strip(),
            )

        if result["ok"]:
            payload = result["data"]
            set_auth_session(token=payload["token"], user=payload["user"])
            st.success("Account created successfully! You are now logged in.")
            st.rerun()
        else:
            st.error(extract_error_message(result["data"], "Registration failed."))

    st.divider()
    st.write("Already have an account?")
    st.page_link("pages/1_Login.py", label="Go to Student Login", icon="🔐")


if __name__ == "__main__":
    main()
