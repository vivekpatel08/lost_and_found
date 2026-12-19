"""Main entry point for the CampusFind Streamlit frontend."""
from pathlib import Path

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

HERO_BANNER_PATH = Path(__file__).resolve().parent / "assets" / "hero_banner.png"


def main() -> None:
    """Render the CampusFind landing page, feature highlights, and quick actions."""
    init_auth_state()
    render_auth_sidebar()

    if HERO_BANNER_PATH.exists():
        st.image(str(HERO_BANNER_PATH), use_container_width=True)
    else:
        st.title("🔎 CampusFind – Smart Lost & Found Management System")

    st.caption(
        "A centralized campus portal where students report lost belongings, log found items, "
        "and search active reports with instant photo previews."
    )

    # Colorful feature overview cards
    f1, f2, f3, f4 = st.columns(4, gap="medium")
    with f1:
        with st.container(border=True):
            st.badge("REPORT LOST", icon="🔴", color="red")
            st.markdown("**Lost Something?**")
            st.caption("Post item details, lost location, date & photo in seconds.")
    with f2:
        with st.container(border=True):
            st.badge("REPORT FOUND", icon="🟢", color="green")
            st.markdown("**Found an Item?**")
            st.caption("Help fellow students recover misplaced campus belongings.")
    with f3:
        with st.container(border=True):
            st.badge("SMART SEARCH", icon="🔎", color="blue")
            st.markdown("**Filter & Find**")
            st.caption("Search by item name, category, campus location & status.")
    with f4:
        with st.container(border=True):
            st.badge("MY REPORTS", icon="📝", color="violet")
            st.markdown("**Full Control**")
            st.caption("Track, edit details, update photos, or remove old reports.")

    st.divider()

    if is_authenticated():
        user = get_current_user() or {}
        st.success(f"Welcome back, **{user.get('full_name', 'Student')}**! Your session is active.")

        c1, c2, c3 = st.columns(3, gap="medium")
        with c1:
            st.metric(label="Student Name", value=user.get("full_name", "-"), border=True)
        with c2:
            st.metric(label="College Email", value=user.get("email", "-"), border=True)
        with c3:
            st.metric(label="Session Status", value="Authenticated", delta="DRF Token Active", border=True)

        st.subheader("Quick Actions")
        n1, n2, n3, n4, n5 = st.columns(5, gap="small")
        with n1:
            with st.container(border=True):
                st.page_link("pages/3_Dashboard.py", label="Dashboard", icon="📊")
        with n2:
            with st.container(border=True):
                st.page_link("pages/4_Report_Lost.py", label="Report Lost", icon="📢")
        with n3:
            with st.container(border=True):
                st.page_link("pages/5_Report_Found.py", label="Report Found", icon="🤝")
        with n4:
            with st.container(border=True):
                st.page_link("pages/6_All_Items.py", label="All Items", icon="🗂️")
        with n5:
            with st.container(border=True):
                st.page_link("pages/7_My_Reports.py", label="My Reports", icon="📝")

        if st.button("Verify Active Session with Backend"):
            token = get_auth_token() or ""
            profile_result = api_get_profile(token)
            if profile_result["ok"]:
                st.success("Token verified by Django backend!")
                st.json(profile_result["data"])
            else:
                st.error(extract_error_message(profile_result["data"]))
    else:
        st.subheader("Get Started")
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            with st.container(border=True):
                st.badge("EXISTING STUDENT", icon="🔐", color="blue")
                st.markdown("### Sign In to CampusFind")
                st.write("Already registered? Log in with your college email to access the dashboard and reports.")
                st.page_link("pages/1_Login.py", label="Open Student Login", icon="🔐")
        with c2:
            with st.container(border=True):
                st.badge("NEW STUDENT", icon="📝", color="green")
                st.markdown("### Create Student Account")
                st.write("New here? Register with your college email in under a minute to report or find items.")
                st.page_link("pages/2_Register.py", label="Open Student Registration", icon="📝")

    st.divider()
    with st.expander("⚙️ System Health Check (Backend API & Database)"):
        if st.button("Check Backend & Database Connection", type="primary"):
            with st.spinner("Contacting Django REST API..."):
                result = check_backend_health()
            if result["ok"]:
                st.success("Backend API and database are connected and healthy!")
                st.json(result["data"])
            else:
                st.error("Connection check failed.")
                st.json(result["data"])


if __name__ == "__main__":
    main()
