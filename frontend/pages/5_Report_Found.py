"""Report Found Item page for CampusFind."""
import streamlit as st

from utils.ui import render_report_item_page

st.set_page_config(
    page_title="Report Found Item | CampusFind",
    page_icon="🤝",
    layout="wide",
)


def main() -> None:
    """Render the protected Report Found Item page."""
    render_report_item_page("found")


if __name__ == "__main__":
    main()
