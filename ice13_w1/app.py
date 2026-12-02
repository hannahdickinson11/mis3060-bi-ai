import pandas as pd
import plotly.express as px
import streamlit as st

from wildcat_data import (
    load_tables, build_monthly,
    ending_aum, total_fees, net_flows, effective_fee_rate_bps, money,
)

# Page setup: must be the first Streamlit command in the file.
st.set_page_config(page_title="Wildcat Capital KPIs", layout="wide")


@st.cache_data
def get_monthly():
    """Read the CSVs and build the monthly table once; later reruns reuse it."""
    return build_monthly(load_tables())


def pct_change(current, previous):
    """Percent change from previous to current, as text like '+19.6% vs 2023'."""
    if previous == 0:
        return None
    change = (current - previous) / abs(previous) * 100
    return f"{change:+.1f}% vs 2023"


monthly = get_monthly()
year_2024 = monthly[monthly["year"] == 2024]
year_2023 = monthly[monthly["year"] == 2023]

st.title("Wildcat Capital — KPI Overview")
st.caption("Full year 2024, all client tiers and regions. Changes are compared with 2023.")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Ending AUM",
        money(ending_aum(year_2024)),
        delta=pct_change(ending_aum(year_2024), ending_aum(year_2023)),
        border=True,
    )

with col2:
    st.metric(
        "Total Fees",
        money(total_fees(year_2024)),
        delta=pct_change(total_fees(year_2024), total_fees(year_2023)),
        border=True,
    )

with col3:
    st.metric(
        "Net Flows",
        money(net_flows(year_2024)),
        delta=pct_change(net_flows(year_2024), net_flows(year_2023)),
        border=True,
    )

with col4:
    st.metric(
        "Effective Fee Rate",
        f"{effective_fee_rate_bps(year_2024):.1f} bps",
        border=True,
    )

# --- Line chart: Ending AUM by month, all years ---------------------------

# One row per month. ending_aum() adds up AUM across tiers and advisors
# inside that one month only; months are never added together.
aum_by_month = pd.DataFrame(
    [
        {"month": month, "ending_aum": ending_aum(rows)}
        for month, rows in monthly.groupby("month")
    ]
)
aum_by_month["aum_label"] = aum_by_month["ending_aum"].apply(money)

fig = px.line(
    aum_by_month,
    x="month",
    y="ending_aum",
    markers=True,
    custom_data=["aum_label"],
    title="Ending AUM by Month",
)
fig.update_traces(
    hovertemplate="%{x|%b %Y}<br>Ending AUM: %{customdata[0]}<extra></extra>"
)
fig.update_yaxes(
    title_text="Ending AUM",
    rangemode="tozero",
    tickprefix="$",
    exponentformat="B",
)
fig.update_xaxes(title_text="Month")

st.plotly_chart(fig, width="stretch")
