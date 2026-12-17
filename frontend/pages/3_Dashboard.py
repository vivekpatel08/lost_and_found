"""Dashboard page for CampusFind."""
import pandas as pd
import streamlit as st

from utils.api import api_get_dashboard, extract_error_message
from utils.auth import render_auth_sidebar, require_auth
from utils.ui import render_item_card

st.set_page_config(
    page_title="Dashboard | CampusFind",
    page_icon="📊",
    layout="wide",
)


def main() -> None:
    """Render CampusFind summary metrics, breakdown chart, and recent reports."""
    render_auth_sidebar()
    token, user = require_auth()

    st.title("📊 CampusFind Dashboard")
    st.caption(f"Live Lost & Found overview for **{user.get('full_name', 'Student')}**")
    st.divider()

    result = api_get_dashboard(token)
    if not result["ok"]:
        st.error(extract_error_message(result["data"], "Unable to load dashboard data."))
        return

    stats = result["data"]
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric(label="Total Lost Items", value=stats.get("total_lost", 0))
    with m2:
        st.metric(label="Total Found Items", value=stats.get("total_found", 0))
    with m3:
        st.metric(label="My Lost Reports", value=stats.get("my_lost", 0))
    with m4:
        st.metric(label="My Found Reports", value=stats.get("my_found", 0))

    st.divider()

    recent_items = stats.get("recent_items", [])
    if not recent_items:
        st.info("No lost or found reports have been submitted yet. Use the sidebar to report an item!")
        return

    df = pd.DataFrame(recent_items)
    with st.expander("Recent Activity Summary by Category & Status"):
        summary_df = (
            df.groupby(["category_name", "status"])
            .size()
            .unstack(fill_value=0)
            .reset_index()
            .rename(columns={"category_name": "Category"})
        )
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

    st.subheader("Recent Item Reports")
    for item in recent_items:
        render_item_card(item, show_reporter=True)


if __name__ == "__main__":
    main()
