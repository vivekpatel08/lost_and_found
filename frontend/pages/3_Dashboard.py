"""Dashboard page for CampusFind."""
import altair as alt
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
    """Render CampusFind colorful metrics, interactive charts, and recent reports."""
    render_auth_sidebar()
    token, user = require_auth()

    st.badge("LIVE ANALYTICS", icon="📊", color="blue")
    st.title("📊 CampusFind Dashboard")
    st.caption(f"Live Lost & Found overview for **{user.get('full_name', 'Student')}**")
    st.divider()

    result = api_get_dashboard(token)
    if not result["ok"]:
        st.error(extract_error_message(result["data"], "Unable to load dashboard data."))
        return

    stats = result["data"]
    total_lost = stats.get("total_lost", 0)
    total_found = stats.get("total_found", 0)
    my_lost = stats.get("my_lost", 0)
    my_found = stats.get("my_found", 0)

    m1, m2, m3, m4 = st.columns(4, gap="medium")
    with m1:
        st.metric(label="🔴 Total Lost Items", value=total_lost, delta="Campus-wide", delta_color="off", border=True)
    with m2:
        st.metric(label="🟢 Total Found Items", value=total_found, delta="Campus-wide", delta_color="normal", border=True)
    with m3:
        st.metric(label="📢 My Lost Reports", value=my_lost, delta="Submitted by you", delta_color="off", border=True)
    with m4:
        st.metric(label="🤝 My Found Reports", value=my_found, delta="Submitted by you", delta_color="normal", border=True)

    st.divider()

    recent_items = stats.get("recent_items", [])
    if not recent_items:
        st.info("No lost or found reports have been submitted yet. Use the sidebar to report an item!")
        return

    df = pd.DataFrame(recent_items)

    c_chart1, c_chart2 = st.columns(2, gap="medium")
    with c_chart1:
        with st.container(border=True):
            st.subheader("Lost vs Found Distribution")
            status_df = pd.DataFrame(
                [
                    {"Status": "LOST", "Count": total_lost},
                    {"Status": "FOUND", "Count": total_found},
                ]
            )
            donut = (
                alt.Chart(status_df)
                .mark_arc(innerRadius=55)
                .encode(
                    theta=alt.Theta(field="Count", type="quantitative"),
                    color=alt.Color(
                        field="Status",
                        type="nominal",
                        scale=alt.Scale(domain=["LOST", "FOUND"], range=["#EF4444", "#10B981"]),
                    ),
                    tooltip=["Status", "Count"],
                )
                .properties(height=260)
            )
            st.altair_chart(donut, use_container_width=True)

    with c_chart2:
        with st.container(border=True):
            st.subheader("Recent Reports by Category")
            cat_df = df.groupby(["category_name", "status"]).size().reset_index(name="Count")
            bar = (
                alt.Chart(cat_df)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
                .encode(
                    x=alt.X("category_name:N", title="Category"),
                    y=alt.Y("Count:Q", title="Reports"),
                    color=alt.Color(
                        "status:N",
                        scale=alt.Scale(domain=["LOST", "FOUND"], range=["#EF4444", "#10B981"]),
                    ),
                    tooltip=["category_name", "status", "Count"],
                )
                .properties(height=260)
            )
            st.altair_chart(bar, use_container_width=True)

    st.subheader("Recent Item Reports")
    for item in recent_items:
        render_item_card(item, show_reporter=True)


if __name__ == "__main__":
    main()
