"""Shared Streamlit UI rendering components for CampusFind item workflows."""
from datetime import date
from typing import Any

import streamlit as st

from utils.api import (
    api_create_item,
    api_delete_item,
    api_get_categories,
    api_list_items,
    extract_error_message,
)
from utils.auth import render_auth_sidebar, require_auth

REPORT_CONFIGS: dict[str, dict[str, str]] = {
    "lost": {
        "title": "📢 Report a Lost Item",
        "badge_label": "LOST ITEM REPORT",
        "badge_color": "red",
        "subtitle": "Share clear details and a photo so anyone who finds your belonging can identify it.",
        "date_field": "lost_date",
        "date_label": "Lost Date *",
        "location_field": "lost_location",
        "location_label": "Lost Location *",
        "location_placeholder": "e.g., Central Library 2nd Floor",
        "submit_label": "Submit Lost Report",
        "success_msg": "Lost item report submitted successfully!",
        "recent_title": "My Recent Lost Reports",
        "empty_msg": "You have not submitted any lost item reports yet.",
    },
    "found": {
        "title": "🤝 Report a Found Item",
        "badge_label": "FOUND ITEM REPORT",
        "badge_color": "green",
        "subtitle": "Log an item you discovered on campus so its rightful owner can recognize and claim it.",
        "date_field": "found_date",
        "date_label": "Found Date *",
        "location_field": "found_location",
        "location_label": "Found Location *",
        "location_placeholder": "e.g., Main Cafeteria Near Counter",
        "submit_label": "Submit Found Report",
        "success_msg": "Found item report submitted successfully!",
        "recent_title": "My Recent Found Reports",
        "empty_msg": "You have not submitted any found item reports yet.",
    },
}


def render_report_item_page(item_type: str) -> None:
    """Render a protected create-and-list page for either 'lost' or 'found' items."""
    cfg = REPORT_CONFIGS[item_type]
    render_auth_sidebar()
    token, _ = require_auth()

    st.badge(cfg["badge_label"], color=cfg["badge_color"])  # type: ignore[arg-type]
    st.title(cfg["title"])
    st.caption(cfg["subtitle"])
    st.divider()

    cat_result = api_get_categories(token)
    if not cat_result["ok"]:
        st.error(extract_error_message(cat_result["data"], "Unable to load item categories."))
        return

    categories = cat_result["data"]
    if not categories:
        st.warning("No categories found in the database. Run `python manage.py seed_categories` on the backend.")
        return

    category_map = {cat["name"]: cat["id"] for cat in categories}

    col_form, col_preview = st.columns([2, 1], gap="large")

    with col_form:
        with st.form(f"report_{item_type}_form", clear_on_submit=True):
            item_name = st.text_input("Item Name *", placeholder="e.g., Blue Hydro Flask Bottle")
            selected_category = st.selectbox("Category *", options=list(category_map.keys()))
            description = st.text_area(
                "Description *",
                placeholder="Mention color, brand, unique marks, stickers, or contents...",
                height=120,
            )
            c1, c2 = st.columns(2)
            with c1:
                report_date = st.date_input(cfg["date_label"], value=date.today(), max_value=date.today())
            with c2:
                report_location = st.text_input(
                    cfg["location_label"],
                    placeholder=cfg["location_placeholder"],
                )

            uploaded_image = st.file_uploader(
                "Upload Item Image (Optional, Max 5 MB)",
                type=["png", "jpg", "jpeg", "webp"],
            )
            submitted = st.form_submit_button(cfg["submit_label"], type="primary", use_container_width=True)

    with col_preview:
        with st.container(border=True):
            st.subheader("🖼️ Image Preview")
            if uploaded_image is not None:
                st.image(uploaded_image, caption=uploaded_image.name, use_container_width=True)
            else:
                st.info("Upload an image in the form to preview it here before submitting.")
            st.caption("Tip: Clear daylight photos help students recognize items faster.")

    if submitted:
        if not item_name.strip() or not description.strip() or not report_location.strip():
            st.error("Please fill in all required fields marked with *.")
        else:
            payload: dict[str, Any] = {
                "item_name": item_name.strip(),
                "category": str(category_map[selected_category]),
                "description": description.strip(),
                cfg["date_field"]: report_date.isoformat(),
                cfg["location_field"]: report_location.strip(),
            }
            with st.spinner("Submitting report..."):
                create_result = api_create_item(
                    token=token,
                    item_type=item_type,
                    payload=payload,
                    image_file=uploaded_image,
                )

            if create_result["ok"]:
                st.success(cfg["success_msg"])
                st.rerun()
            else:
                st.error(extract_error_message(create_result["data"], "Failed to submit report."))

    st.divider()
    st.subheader(cfg["recent_title"])
    my_items = api_list_items(token, item_type=item_type, params={"mine": "true"})
    if not my_items["ok"]:
        st.error(extract_error_message(my_items["data"], "Could not load your reports."))
        return

    items = my_items["data"]
    if not items:
        st.info(cfg["empty_msg"])
        return

    for item in items[:5]:
        with st.container(border=True):
            c_img, c_info, c_act = st.columns([1, 3, 1])
            with c_img:
                if item.get("image_url"):
                    st.image(item["image_url"], use_container_width=True)
                else:
                    st.caption("No image")
            with c_info:
                st.markdown(f"**{item['item_name']}**")
                with st.container(horizontal=True):
                    st.badge(item["category_name"], icon="🏷️", color="violet")
                    st.badge(item[cfg["location_field"]], icon="📍", color="blue")
                    st.badge(item[cfg["date_field"]], icon="📅", color="orange")
                st.write(item["description"])
            with c_act:
                if st.button("Delete", key=f"del_{item_type}_{item['id']}", type="secondary", use_container_width=True):
                    del_res = api_delete_item(token, item_type=item_type, item_id=item["id"])
                    if del_res["ok"]:
                        st.success("Report deleted.")
                        st.rerun()
                    else:
                        st.error(extract_error_message(del_res["data"]))


def render_item_card(item: dict[str, Any], show_reporter: bool = True) -> None:
    """Render a vibrant, consistent card for a normalized Lost or Found item."""
    is_lost = item.get("status") == "LOST"

    with st.container(border=True):
        col_top_left, col_top_right = st.columns([4, 1])
        with col_top_left:
            st.markdown(f"### {item.get('item_name', 'Unnamed Item')}")
        with col_top_right:
            if is_lost:
                st.badge("LOST", icon="🔴", color="red")
            else:
                st.badge("FOUND", icon="🟢", color="green")

        with st.container(horizontal=True):
            st.badge(item.get("category_name", "Other"), icon="🏷️", color="violet")
            st.badge(item.get("location", "Campus"), icon="📍", color="blue")
            st.badge(item.get("event_date", "-"), icon="📅", color="orange")

        col_img, col_details = st.columns([1, 2], gap="medium")
        with col_img:
            if item.get("image_url"):
                st.image(item["image_url"], use_container_width=True)
            else:
                st.info("📷 No photo uploaded")

        with col_details:
            st.write(item.get("description", ""))
            if show_reporter:
                contact = item.get("reporter_contact") or "Not provided"
                st.info(
                    f"👤 **{item.get('reporter_name', 'Student')}** · "
                    f"✉️ {item.get('reporter_email', '')} · 📞 {contact}"
                )
