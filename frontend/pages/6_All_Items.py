"""All Items & Search page for CampusFind."""
import pandas as pd
import streamlit as st

from utils.api import api_get_all_items, api_get_categories, extract_error_message
from utils.auth import render_auth_sidebar, require_auth
from utils.ui import render_item_card

st.set_page_config(
    page_title="All Items | CampusFind",
    page_icon="🗂️",
    layout="wide",
)


def main() -> None:
    """Render searchable and filterable listing of all Lost and Found items."""
    render_auth_sidebar()
    token, _ = require_auth()

    st.badge("CAMPUS DIRECTORY", icon="🗂️", color="violet")
    st.title("🗂️ All Lost & Found Items")
    st.caption("Browse reported belongings across campus or filter by name, category, location, and status.")
    st.divider()

    cat_result = api_get_categories(token)
    categories = cat_result["data"] if cat_result["ok"] else []
    category_options: dict[str, str] = {"All Categories": ""}
    for cat in categories:
        category_options[cat["name"]] = str(cat["id"])

    with st.container(border=True):
        f1, f2, f3, f4 = st.columns([2, 1.5, 1.5, 1])
        with f1:
            search_query = st.text_input("Search by Item Name", placeholder="e.g., Calculator, ID Card, Bottle")
        with f2:
            selected_category_label = st.selectbox("Filter by Category", options=list(category_options.keys()))
        with f3:
            location_query = st.text_input("Filter by Location", placeholder="e.g., Library, Cafeteria")
        with f4:
            status_choice = st.selectbox("Status", options=["All", "Lost", "Found"])

    params = {}
    if search_query.strip():
        params["search"] = search_query.strip()
    if category_options[selected_category_label]:
        params["category"] = category_options[selected_category_label]
    if location_query.strip():
        params["location"] = location_query.strip()
    if status_choice != "All":
        params["status"] = status_choice.lower()

    items_result = api_get_all_items(token, params=params)
    if not items_result["ok"]:
        st.error(extract_error_message(items_result["data"], "Unable to fetch items."))
        return

    items = items_result["data"]
    st.write(f"Showing **{len(items)}** matching report(s).")

    if not items:
        st.info("No matching items found. Try adjusting your search or filter criteria.")
        return

    view_mode = st.radio("Layout", options=["Card View", "Table View"], horizontal=True)

    if view_mode == "Table View":
        df = pd.DataFrame(items)[
            ["status", "item_name", "category_name", "location", "event_date", "reporter_name"]
        ].rename(
            columns={
                "status": "Status",
                "item_name": "Item Name",
                "category_name": "Category",
                "location": "Location",
                "event_date": "Date",
                "reporter_name": "Reported By",
            }
        )
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        for idx in range(0, len(items), 2):
            cols = st.columns(2, gap="medium")
            for offset, col in enumerate(cols):
                if idx + offset < len(items):
                    with col:
                        render_item_card(items[idx + offset], show_reporter=True)


if __name__ == "__main__":
    main()
