"""My Reports management page for CampusFind."""
from datetime import date, datetime
from typing import Any

import streamlit as st

from utils.api import (
    api_delete_item,
    api_get_all_items,
    api_get_categories,
    api_update_item,
    extract_error_message,
)
from utils.auth import render_auth_sidebar, require_auth
from utils.ui import render_item_card

st.set_page_config(
    page_title="My Reports | CampusFind",
    page_icon="📝",
    layout="wide",
)


def _parse_iso_date(raw_date: str) -> date:
    """Parse YYYY-MM-DD date strings safely with a fallback to today."""
    try:
        return datetime.strptime(raw_date, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return date.today()


def _render_edit_form(
    token: str,
    item: dict[str, Any],
    category_map: dict[str, int],
) -> None:
    """Render an inline edit form for a user's own Lost or Found report."""
    item_type = "lost" if item["status"] == "LOST" else "found"
    date_field = "lost_date" if item_type == "lost" else "found_date"
    location_field = "lost_location" if item_type == "lost" else "found_location"
    category_names = list(category_map.keys())
    current_cat_index = (
        category_names.index(item["category_name"])
        if item.get("category_name") in category_names
        else 0
    )

    with st.form(f"edit_{item_type}_{item['id']}"):
        new_name = st.text_input("Item Name *", value=item.get("item_name", ""))
        new_cat = st.selectbox("Category *", options=category_names, index=current_cat_index)
        new_desc = st.text_area("Description *", value=item.get("description", ""), height=100)
        c1, c2 = st.columns(2)
        with c1:
            new_date = st.date_input(
                "Date *",
                value=_parse_iso_date(item.get("event_date", "")),
                max_value=date.today(),
            )
        with c2:
            new_location = st.text_input("Location *", value=item.get("location", ""))

        new_image = st.file_uploader(
            "Replace Image (Optional)",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"img_edit_{item_type}_{item['id']}",
        )
        save_clicked = st.form_submit_button("Save Changes", type="primary")

    if save_clicked:
        if not new_name.strip() or not new_desc.strip() or not new_location.strip():
            st.error("Item Name, Description, and Location cannot be empty.")
            return

        payload = {
            "item_name": new_name.strip(),
            "category": str(category_map[new_cat]),
            "description": new_desc.strip(),
            date_field: new_date.isoformat(),
            location_field: new_location.strip(),
        }
        with st.spinner("Updating report..."):
            res = api_update_item(
                token=token,
                item_type=item_type,
                item_id=item["id"],
                payload=payload,
                image_file=new_image,
            )

        if res["ok"]:
            st.success("Report updated successfully!")
            st.rerun()
        else:
            st.error(extract_error_message(res["data"], "Failed to update report."))


def main() -> None:
    """Render the protected My Reports page with view, edit, and delete controls."""
    render_auth_sidebar()
    token, _ = require_auth()

    st.badge("PERSONAL REPORTS", icon="📝", color="orange")
    st.title("📝 My Reports")
    st.caption("View details, update information, or delete your submitted lost and found reports.")
    st.divider()

    status_filter = st.radio(
        "Filter My Reports",
        options=["All", "Lost", "Found"],
        horizontal=True,
    )

    params: dict[str, str] = {"mine": "true"}
    if status_filter != "All":
        params["status"] = status_filter.lower()

    items_result = api_get_all_items(token, params=params)
    if not items_result["ok"]:
        st.error(extract_error_message(items_result["data"], "Unable to load your reports."))
        return

    cat_result = api_get_categories(token)
    categories = cat_result["data"] if cat_result["ok"] else []
    category_map = {cat["name"]: cat["id"] for cat in categories}

    items = items_result["data"]
    if not items:
        st.info("No reports found under this filter.")
        return

    for item in items:
        item_type = "lost" if item["status"] == "LOST" else "found"
        render_item_card(item, show_reporter=False)

        c_edit, c_delete = st.columns([4, 1])
        with c_edit:
            with st.expander(f"Edit Report: {item['item_name']}"):
                if category_map:
                    _render_edit_form(token, item, category_map)
                else:
                    st.warning("Categories unavailable; cannot edit right now.")
        with c_delete:
            if st.button(
                "Delete Report",
                key=f"my_del_{item_type}_{item['id']}",
                type="secondary",
                use_container_width=True,
            ):
                del_res = api_delete_item(token, item_type=item_type, item_id=item["id"])
                if del_res["ok"]:
                    st.success("Report deleted.")
                    st.rerun()
                else:
                    st.error(extract_error_message(del_res["data"], "Failed to delete report."))

        st.divider()


if __name__ == "__main__":
    main()
