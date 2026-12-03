"""Wildcat Capital Insights: entry point.

Run from the hw08/ folder:  streamlit run streamlit_app.py

This file runs on EVERY rerun, before the selected page. It
1. sets up the page and the card styles,
2. loads the data once (cached in app_shared.load_data),
3. draws the shared sidebar filters (stored with key= in st.session_state,
   so they keep their values when you switch pages),
4. hands over to the selected page with st.navigation.
"""

import streamlit as st

from app_shared import inject_css, load_data

st.set_page_config(
    page_title="Wildcat Capital Insights",
    page_icon=":material/insights:",
    layout="wide",
)
inject_css()

monthly, _ = load_data()

# --- Shared sidebar filters (apply to every page) ----------------------------
year_options = sorted(monthly["year"].astype(int).unique().tolist())
tier_options = sorted(monthly["client_tier"].dropna().unique().tolist())
region_options = sorted(monthly["region"].dropna().unique().tolist())

# Defaults are set once; after that the widgets remember the user's choice.
st.session_state.setdefault("year", year_options[-1])        # latest year (2024)
st.session_state.setdefault("tiers", tier_options)            # every tier on
st.session_state.setdefault("regions", region_options)        # every region on

with st.sidebar:
    st.markdown("### :material/tune: Filters")
    st.select_slider("Year", options=year_options, key="year")
    st.pills("Client tier", tier_options, selection_mode="multi", key="tiers")
    st.pills("Region", region_options, selection_mode="multi", key="regions")
    st.caption("Click a pill to switch it on or off. These filters apply to every page.")

# --- Pages -------------------------------------------------------------------
pages = st.navigation([
    st.Page("app_pages/growth_overview.py", title="Growth Overview",
            icon=":material/trending_up:", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer",
            icon=":material/badge:"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer",
            icon=":material/person_search:"),
    st.Page("app_pages/about.py", title="About",
            icon=":material/info:"),
])
pages.run()
