"""Main entry point for the CampusFind Streamlit frontend."""
import streamlit as st

from utils.api import api_get_profile, check_backend_health, extract_error_message
from utils.auth import (
    get_auth_token,
    get_current_user,
    init_auth_state,
    is_authenticated,
    render_auth_sidebar,
)

st.set_page_config(
    page_title="CampusFind | Smart Lost & Found",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    """Render the CampusFind landing page and auth/system status."""
    init_auth_state()
    render_auth_sidebar()

    st.title("CampusFind – Smart Lost & Found Management System")
    st.subheader("Campus Portal for Reporting & Finding Belongings")
    st.write(
        "Report lost belongings, list found items on campus, and search active reports "
        "through a decoupled Streamlit + Django REST Framework + MySQL architecture."
    )

    st.divider()

    if is_authenticated():
        user = get_current_user() or {}
        st.success(f"Welcome back, **{user.get('full_name', 'Student')}**!")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(label="Student Name", value=user.get("full_name", "-"))
        with col2:
            st.metric(label="College Email", value=user.get("email", "-"))
        with col3:
            st.metric(label="Session Status", value="Authenticated", delta="DRF Token")

        if st.button("Verify Active Session with Backend (/api/auth/me/)"):
            token = get_auth_token() or ""
            profile_result = api_get_profile(token)
            if profile_result["ok"]:
                st.success("Token verified by Django backend!")
                st.json(profile_result["data"])
            else:
                st.error(extract_error_message(profile_result["data"]))

        st.subheader("Quick Navigation")
        n1, n2, n3, n4, n5 = st.columns(5)
        with n1:
            st.page_link("pages/3_Dashboard.py", label="Dashboard", icon="📊")
        with n2:
            st.page_link("pages/4_Report_Lost.py", label="Report Lost", icon="📢")
        with n3:
            st.page_link("pages/5_Report_Found.py", label="Report Found", icon="🤝")
        with n4:
            st.page_link("pages/6_All_Items.py", label="All Items", icon="🗂️")
        with n5:
            st.page_link("pages/7_My_Reports.py", label="My Reports", icon="📝")
    else:
        st.info("Please log in or register to report lost/found items and manage your reports.")
        c1, c2 = st.columns(2)
        with c1:
            st.page_link("pages/1_Login.py", label="Student Login", icon="🔐")
        with c2:
            st.page_link("pages/2_Register.py", label="Student Registration", icon="📝")

    st.divider()
    with st.expander("System Health Check (Django + MySQL)"):
        if st.button("Check Backend & MySQL Connection", type="primary"):
            with st.spinner("Contacting Django REST API..."):
                result = check_backend_health()
            if result["ok"]:
                st.success("Backend API and MySQL database are connected and healthy!")
                st.json(result["data"])
            else:
                st.error("Connection check failed.")
                st.json(result["data"])


if __name__ == "__main__":
    main()
