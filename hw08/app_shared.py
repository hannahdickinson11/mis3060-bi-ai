"""Helpers shared by every page: cached data, filters, cards and chart style.

Streamlit code is allowed here (unlike wildcat/metrics.py). The pages import
from this file, so each page applies the shared sidebar filters, and draws
cards, titles and charts, the same way.
"""

import pandas as pd
import streamlit as st

from wildcat.data import build_monthly, client_snapshots, load_tables
from wildcat.metrics import money

# Week 11 colors: one accent for the thing to look at, grey for the rest.
ACCENT = "#118DFF"
MUTED = "#C8CED6"
TEXT = "#1F2A37"
GRID = "#E8EEF5"

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# White cards on the pale blue page. Cards are st.container(key="card-...");
# Streamlit gives each keyed container the CSS class "st-key-<key>".
CSS = """
<style>
[class*="st-key-card-"], [data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #DCE6F2;
    border-radius: 14px;
    box-shadow: 0 1px 3px rgba(16, 42, 67, 0.06);
}
[class*="st-key-card-"] { padding: 18px 20px 10px 20px; }
[data-testid="stMetric"] { padding: 16px 20px; }
/* No link icons next to headings */
[data-testid="stHeaderActionElements"] { display: none; }
[class*="st-key-card-"] h4 {
    font-size: 1.05rem; font-weight: 650; line-height: 1.35;
    padding: 0 0 0.25rem 0;
}
</style>
"""


def inject_css():
    """Add the card styles to the page (called once per rerun from streamlit_app.py)."""
    st.markdown(CSS, unsafe_allow_html=True)


def esc(text):
    """Escape $ so Streamlit doesn't read '$2.0B ... $77M' as a math formula."""
    return str(text).replace("$", r"\$")


@st.cache_data(show_spinner="Loading Wildcat data…")
def load_data():
    """Read the CSVs and build both tables ONCE; every page and rerun reuses them."""
    tables = load_tables()
    return build_monthly(tables), client_snapshots(tables)


# --- Shared filters ---------------------------------------------------------------

def filters():
    """The shared sidebar filters, read from st.session_state (set in streamlit_app.py)."""
    return (
        st.session_state["year"],
        st.session_state.get("tiers") or [],
        st.session_state.get("regions") or [],
    )


def apply_filters(df):
    """Keep rows in the selected tiers and regions (ALL years, for LY and trends)."""
    _, tiers, regions = filters()
    return df[df["client_tier"].isin(tiers) & df["region"].isin(regions)]


def _list_text(chosen, all_options, word):
    """'All' when everything is picked, otherwise 'HNW, UHNW'."""
    if sorted(chosen) == sorted(all_options):
        return "All"
    return ", ".join(chosen) if chosen else f"no {word}"


def filter_caption(extra=""):
    """Caption stating the active shared filters, e.g. 'Year: 2024 · Tiers: All · …'."""
    year, tiers, regions = filters()
    monthly, _ = load_data()
    all_tiers = sorted(monthly["client_tier"].unique())
    all_regions = sorted(monthly["region"].unique())
    years = set(monthly["year"].unique())
    compare = (f"compared with {year - 1}" if (year - 1) in years
               else "no earlier year to compare with")
    text = (f"**Filters:** Year: {year} · Tiers: {_list_text(tiers, all_tiers, 'tiers')} · "
            f"Regions: {_list_text(regions, all_regions, 'regions')} · {compare}")
    if extra:
        text += f" · {extra}"
    st.caption(esc(text))


def stop_if_empty(df, what="these filters"):
    """Show a friendly warning and stop the page if there is nothing to show."""
    _, tiers, regions = filters()
    if not tiers or not regions:
        st.warning("Switch on at least one client tier and one region in the sidebar.")
        st.stop()
    if df.empty:
        st.warning(f"No data for {what}. Try a wider selection in the sidebar.")
        st.stop()


def keep_valid(key, options):
    """If a remembered selection is no longer an option (filters changed), reset it to the first option."""
    if st.session_state.get(key) not in options:
        st.session_state[key] = options[0]


# --- Layout helpers -----------------------------------------------------------------

def headline(text):
    """The page's insight title (one per page or section)."""
    st.subheader(esc(text), anchor=False)


def card(key):
    """A white card: use as  `with card("trend"): ...`  (key must be unique on the page)."""
    return st.container(key=f"card-{key}")


def card_title(text, note=None):
    """Insight title at the top of a card; wraps instead of being cut off."""
    st.markdown(f"#### {esc(text)}")  # heading links are hidden by the CSS above
    if note:
        st.caption(esc(note))


def pct_delta(current, previous, label):
    """Delta text for st.metric like '+19.6% vs 2023'; None if there is no prior value."""
    if pd.isna(current) or pd.isna(previous) or previous == 0:
        return None
    return f"{(current - previous) / abs(previous) * 100:+.1f}% vs {label}"


def _both(current, previous):
    """True when both values exist, so a change badge makes sense."""
    return not (pd.isna(current) or pd.isna(previous))


def money_delta(current, previous, label):
    """Dollar change badge, e.g. '+$0.75B vs 2023' (None when there is no prior value)."""
    if not _both(current, previous):
        return None
    diff = current - previous
    return f"{'+' if diff >= 0 else ''}{money(diff)} vs {label}"


def pts_delta(current, previous, label):
    """Change in a percentage, in percentage points, e.g. '+0.12 pts vs 2023'."""
    if not _both(current, previous):
        return None
    return f"{(current - previous) * 100:+.2f} pts vs {label}"


def bps_delta(current, previous, label):
    """Change in a rate already in bps, e.g. '-0.8 bps vs 2023'."""
    if not _both(current, previous):
        return None
    return f"{current - previous:+.1f} bps vs {label}"


def count_delta(current, previous, label):
    """Change in a count, e.g. '+42 vs 2023'."""
    if not _both(current, previous):
        return None
    return f"{current - previous:+,.0f} vs {label}"


def monthly_aum(df):
    """Ending AUM per month (summed within each month only, never across months)."""
    return df.groupby("month", as_index=False)["ending_aum"].sum()


# --- Chart style -------------------------------------------------------------------

def style_fig(fig, height=330):
    """One look for every chart: no Plotly title (the card has it), light grid, legend below."""
    fig.update_layout(
        height=height,
        margin={"t": 10, "b": 10, "l": 10, "r": 10},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Source Sans Pro, sans-serif", "color": TEXT, "size": 13},
        legend={"orientation": "h", "y": -0.18, "x": 0},
        hoverlabel={"bgcolor": "white"},
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=MUTED)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=MUTED)
    return fig


def padded_range(values, room=0.22):
    """Axis range from zero with extra room so labels outside the bars aren't clipped."""
    values = [v for v in values if pd.notna(v)]
    low, high = min(values + [0]), max(values + [0])
    span = (high - low) or 1
    return [low - room * span if low < 0 else 0, high + room * span]
