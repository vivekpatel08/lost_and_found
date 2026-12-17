"""Report Lost Item page for CampusFind."""
import streamlit as st

from utils.ui import render_report_item_page

st.set_page_config(
    page_title="Report Lost Item | CampusFind",
    page_icon="📢",
    layout="wide",
)


def main() -> None:
    """Render the protected Report Lost Item page."""
    render_report_item_page("lost")


if __name__ == "__main__":
    main()
