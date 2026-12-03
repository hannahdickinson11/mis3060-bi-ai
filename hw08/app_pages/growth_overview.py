"""Growth Overview: rebuilds Assignment 7 report page 1, "Growth Drivers".

Question: Where did this year's AUM growth come from, new money (net flows)
or market change, and which client tiers and regions drove it?

Layout: KPI cards / waterfall + AUM trend / split by tier + split by region.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app_shared import (ACCENT, MONTH_NAMES, MUTED, apply_filters, card,
                        card_title, filter_caption, filters, headline,
                        load_data, money_delta, monthly_aum, padded_range,
                        pct_delta, pts_delta, stop_if_empty, style_fig)
from wildcat.metrics import growth_split, money, pct

monthly, _ = load_data()
year, _, _ = filters()
filtered = apply_filters(monthly)               # all years, chosen tiers/regions
this_year = filtered[filtered["year"] == year]

st.title("Growth Overview", anchor=False)
filter_caption()
stop_if_empty(this_year, f"{year} with these tiers and regions")

split = growth_split(filtered, year)
split_ly = growth_split(filtered, year - 1)      # last year's split, for the change badges
has_prior = not pd.isna(split["ending_aum_ly"])
aum_change = split["ending_aum"] - split["ending_aum_ly"]

# --- Insight title (computed, so it stays true for any year and filter) ------
if not has_prior:
    headline(f"Ending AUM was {money(split['ending_aum'])} in {year}; there is no prior "
             "year to split growth into flows and market")
elif aum_change > 0:
    share = split["market_change"] / aum_change
    if share >= 0.5:
        headline(f"Market change drove {share:.0%} of {year}'s {money(aum_change)} AUM growth")
    else:
        headline(f"Net flows drove {1 - share:.0%} of {year}'s {money(aum_change)} AUM growth")
else:
    headline(f"AUM fell {money(-aum_change)} in {year}: market change "
             f"{money(split['market_change'])} vs net flows {money(split['net_flows'])}")
st.caption("Market Change = the year's AUM change minus net flows. It includes investment "
           "performance, fees and other cash effects, so it is not pure market return.")

# --- Row 1: KPI cards -------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending AUM", money(split["ending_aum"]),
          delta=pct_delta(split["ending_aum"], split["ending_aum_ly"], year - 1),
          help="AUM in the last month of the year (a balance, never summed across months).")
# Badges compare with last year: $ for flows, points for a rate. With no
# prior year (e.g. 2020, or 2021's market change) the badge is left off.
ly_flows = split_ly["net_flows"] if has_prior else float("nan")
c2.metric("Net Flows", money(split["net_flows"]),
          delta=money_delta(split["net_flows"], ly_flows, year - 1),
          help="Deposits minus withdrawals, summed over the year.")
c3.metric("Market Change", money(split["market_change"]),
          delta=money_delta(split["market_change"], split_ly["market_change"], year - 1),
          help="(Ending AUM − Ending AUM LY) − Net Flows.")
c4.metric("Organic Growth", pct(split["organic_growth_rate"], 2),
          delta=pts_delta(split["organic_growth_rate"], split_ly["organic_growth_rate"], year - 1),
          help="Net Flows ÷ Ending AUM last year.")


def trend_card():
    """AUM by month, this year vs last year. A line, so the axis may zoom (not from 0)."""
    now = monthly_aum(this_year)
    ly = monthly_aum(filtered[filtered["year"] == year - 1])
    if has_prior and split["aum_yoy_pct"] >= 0:
        title = f"{year} finished {pct(split['aum_yoy_pct'])} above {year - 1}"
    elif has_prior:
        title = f"{year} finished {pct(-split['aum_yoy_pct'])} below {year - 1}"
    else:
        title = f"Ending AUM by month, {year}"
    with card("trend"):
        card_title(title, "Ending AUM by month" + (f"; dashed = {year - 1}" if has_prior else ""))
        fig = go.Figure()
        if not ly.empty:
            fig.add_scatter(x=[MONTH_NAMES[m.month - 1] for m in ly["month"]],
                            y=ly["ending_aum"], name=str(year - 1), mode="lines",
                            line={"color": MUTED, "dash": "dash", "width": 2},
                            hovertemplate="%{x}: %{y:$,.0f}<extra>" + str(year - 1) + "</extra>")
        fig.add_scatter(x=[MONTH_NAMES[m.month - 1] for m in now["month"]],
                        y=now["ending_aum"], name=str(year), mode="lines+markers",
                        line={"color": ACCENT, "width": 3},
                        hovertemplate="%{x}: %{y:$,.0f}<extra>" + str(year) + "</extra>")
        style_fig(fig)
        fig.update_yaxes(tickprefix="$")
        st.plotly_chart(fig, width="stretch")


if not has_prior:
    trend_card()
    st.info(f"{year} is the first year in the data, so the flows-vs-market charts need a "
            "prior year and are not shown. Move the Year slider to a later year.")
    st.stop()

# --- Row 2: waterfall + trend --------------------------------------------------------
left, right = st.columns(2)
with left, card("waterfall"):
    card_title(f"New money vs market change, {year}",
               f"Net flows {money(split['net_flows'])} + market change "
               f"{money(split['market_change'])} = AUM change {money(aum_change)}")
    fig = go.Figure(go.Waterfall(
        x=["Net Flows", "Market Change", "Total AUM change"],
        measure=["relative", "relative", "total"],
        y=[split["net_flows"], split["market_change"], 0],
        text=[money(split["net_flows"]), money(split["market_change"]), money(aum_change)],
        textposition="outside",
        cliponaxis=False,
        increasing={"marker": {"color": MUTED}},
        decreasing={"marker": {"color": MUTED}},
        totals={"marker": {"color": ACCENT}},
        connector={"line": {"color": MUTED}},
        hoverinfo="skip",
    ))
    style_fig(fig)
    fig.update_layout(showlegend=False)
    running = [split["net_flows"], split["net_flows"] + split["market_change"], aum_change]
    fig.update_yaxes(tickprefix="$", range=padded_range(running, room=0.15))
    st.plotly_chart(fig, width="stretch")
with right:
    trend_card()


# --- Row 3: the same split by client tier and by region ------------------------------
def split_by(column):
    """Growth split for each value of column (tier or region), sorted by AUM change."""
    rows = []
    for value, group in filtered.groupby(column):
        s = growth_split(group, year)
        rows.append({column: value, "net_flows": s["net_flows"],
                     "market_change": s["market_change"],
                     "aum_change": s["ending_aum"] - s["ending_aum_ly"]})
    return pd.DataFrame(rows).dropna().sort_values("aum_change")


SPLIT_HEIGHT = 440   # same for both cards so they line up side by side


def split_chart(table, column):
    """Horizontal bars from zero: net flows (accent) vs market change (grey)."""
    fig = go.Figure()
    for col, name, color in [("market_change", "Market Change", MUTED),
                             ("net_flows", "Net Flows", ACCENT)]:
        fig.add_bar(y=table[column], x=table[col], name=name, orientation="h",
                    marker_color=color, text=[money(v) for v in table[col]],
                    textposition="outside", cliponaxis=False)
    style_fig(fig, height=SPLIT_HEIGHT)
    fig.update_layout(barmode="group", legend={"traceorder": "reversed"})
    fig.update_xaxes(tickprefix="$",
                     range=padded_range(list(table["net_flows"]) + list(table["market_change"])))
    return fig


by_tier = split_by("client_tier")
by_region = split_by("region")
left, right = st.columns(2)

with left, card("tiers"):
    if by_tier.empty:
        card_title("Growth by client tier")
        st.info("No tier has both years of data for this selection.")
    else:
        best, total = by_tier.iloc[-1], by_tier["aum_change"].sum()
        if total > 0:
            title = (f"{best['client_tier']} added the most AUM in {year}; net flows were "
                     f"{by_tier['net_flows'].sum() / total:.0%} of total growth")
        else:
            worst = by_tier.iloc[0]
            title = (f"{worst['client_tier']} lost the most AUM in {year} "
                     f"({money(worst['aum_change'])}); every tier still had "
                     f"{'positive' if (by_tier['net_flows'] > 0).all() else 'mixed'} net flows")
        card_title(title, "Sorted by AUM change, largest at the top")
        st.plotly_chart(split_chart(by_tier, "client_tier"), width="stretch")

with right, card("regions"):
    if by_region.empty:
        card_title("Growth by region")
        st.info("No region has both years of data for this selection.")
    else:
        best = by_region.iloc[-1]
        verb = "added the most AUM" if best["aum_change"] > 0 else "lost the least AUM"
        k = int((by_region["market_change"].abs() > by_region["net_flows"].abs()).sum())
        card_title(f"{best['region']} {verb} in {year}; market change outweighed net flows "
                   f"in {k} of {len(by_region)} regions",
                   "Sorted by AUM change, largest at the top")
        st.plotly_chart(split_chart(by_region, "region"), width="stretch")
