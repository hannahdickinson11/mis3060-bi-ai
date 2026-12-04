"""Advisor Explorer: extends Assignment 7 report page 2, "Segment Detail".

Question: Which advisors are above or below the firm on fee rate, and what
does one advisor's book look like?

The drill-down starts on "All advisors (firm)". With Tier = HNW and
Year = 2024 it shows the same numbers as the Power BI "Segment Detail" page.
"""

import plotly.graph_objects as go
import streamlit as st

from app_shared import (ACCENT, MONTH_NAMES, MUTED, apply_filters, bps_delta,
                        card, card_title, count_delta, filter_caption,
                        filters, headline, keep_valid, load_data,
                        money_delta, monthly_aum, pct_delta, pts_delta,
                        stop_if_empty, style_fig)
import pandas as pd

from wildcat.metrics import (FEE_GAP_FLAG_BPS, advisor_scorecard, bps,
                             alpha_signal, avg_aum_per_client,
                             client_year_table, effective_fee_rate_bps,
                             ending_aum, ending_clients, fee_yield_bps,
                             growth_split, money, pct, weighted_alpha)

FIRM = "All advisors (firm)"

monthly, snaps = load_data()
year, _, _ = filters()
filtered = apply_filters(monthly)
this_year = filtered[filtered["year"] == year]

st.title("Advisor Explorer", anchor=False)
filter_caption()
stop_if_empty(this_year, f"{year} with these tiers and regions")

# --- Scorecard: every advisor vs the firm ---------------------------------------
firm_rate = effective_fee_rate_bps(this_year)
scores = advisor_scorecard(this_year)
n_above = int((scores["flag"] == "Above firm").sum())
n_below = int((scores["flag"] == "Below firm").sum())


n_flagged = n_above + n_below
headline(f"{n_flagged} advisor{' is' if n_flagged == 1 else 's are'} flagged on fee rate "
         f"vs the firm's {firm_rate:.1f} bps")
st.caption(f"{year}: {n_above} above and {n_below} below the firm by at least "
           f"{FEE_GAP_FLAG_BPS:.0f} bps.")

with card("scorecard"):
    card_title("Advisor scorecard",
               f"Fee rate = fees × 12 × 10,000 ÷ fee basis, recomputed from sums. Gap vs firm = "
               f"advisor rate − firm rate (same filters); flagged at ±{FEE_GAP_FLAG_BPS:.0f} bps.")
    # AUM in $M so the progress bars read well; raw numbers, formatted by Streamlit.
    # Flag gets a colored marker so the few flagged advisors stand out.
    marker = {"Above firm": "🔺 Above firm", "Below firm": "🔻 Below firm"}
    show = scores.assign(ending_aum_m=scores["ending_aum"] / 1e6,
                         flag=scores["flag"].map(lambda f: marker.get(f, f)))
    st.dataframe(
        show[["advisor", "region", "ending_aum_m", "clients", "fee_rate_bps",
              "gap_vs_firm_bps", "flag"]],
        hide_index=True,
        width="stretch",
        column_config={
            "advisor": st.column_config.TextColumn("Advisor"),
            "region": st.column_config.TextColumn("Region"),
            "ending_aum_m": st.column_config.ProgressColumn(
                "Ending AUM", format="$%.0fM", min_value=0,
                max_value=float(show["ending_aum_m"].max())),
            "clients": st.column_config.NumberColumn("Clients", format="%d"),
            "fee_rate_bps": st.column_config.NumberColumn("Fee rate", format="%.1f bps"),
            "gap_vs_firm_bps": st.column_config.NumberColumn("Gap vs firm", format="%+.1f bps"),
            "flag": st.column_config.TextColumn("Flag"),
        },
    )

# --- Drill-down: one advisor (or the whole firm) -----------------------------------
st.divider()
options = [FIRM] + sorted(scores["advisor"])
keep_valid("advisor", options)
choice = st.selectbox("Drill into an advisor", options, key="advisor")

if choice == FIRM:
    scope, scope_snaps, who = filtered, apply_filters(snaps), "All advisors"
else:
    scope = filtered[filtered["advisor"] == choice]
    scope_snaps = apply_filters(snaps)
    scope_snaps = scope_snaps[scope_snaps["advisor"] == choice]
    who = choice

scope_year = scope[scope["year"] == year]
stop_if_empty(scope_year, f"{who} in {year}")
split = growth_split(scope, year)
alpha = weighted_alpha(scope_year)

# Last year, for the change badges (NaN -> no badge when there is no prior year).
scope_ly = scope[scope["year"] == year - 1]
has_ly = not scope_ly.empty
split_ly = growth_split(scope, year - 1)
NAN = float("nan")

headline(f"{who}: {year} detail")
r1 = st.columns(4)
r1[0].metric("Ending AUM", money(ending_aum(scope_year)),
             delta=pct_delta(split["ending_aum"], split["ending_aum_ly"], year - 1))
n_clients = ending_clients(scope_year)
r1[1].metric("Ending Clients", "n/a" if pd.isna(n_clients) else f"{n_clients:,.0f}",
             delta=count_delta(ending_clients(scope_year),
                               ending_clients(scope_ly) if has_ly else NAN, year - 1))
r1[2].metric("Avg AUM per Client", money(avg_aum_per_client(scope_year)),
             delta=pct_delta(avg_aum_per_client(scope_year),
                             avg_aum_per_client(scope_ly) if has_ly else NAN, year - 1))
r1[3].metric("Fee Yield", bps(fee_yield_bps(scope_year)),
             delta=bps_delta(fee_yield_bps(scope_year),
                             fee_yield_bps(scope_ly) if has_ly else NAN, year - 1),
             help="Fees × 12 × 10,000 ÷ sum of monthly AUM.")
r2 = st.columns(4)
r2[0].metric("AUM-Weighted Alpha", pct(alpha, 2),
             delta=pts_delta(alpha, weighted_alpha(scope_ly) if has_ly else NAN, year - 1),
             help="Last month, weighted by AUM; suspect returns excluded.")
r2[1].metric("Alpha Signal", alpha_signal(alpha),
             help="Outperforming ≥ +2%, Lagging ≤ −2%, otherwise In line.")
r2[2].metric("Net Flows", money(split["net_flows"]),
             delta=money_delta(split["net_flows"], split_ly["net_flows"] if has_ly else NAN,
                               year - 1))
r2[3].metric("Market Change", money(split["market_change"]),
             delta=money_delta(split["market_change"], split_ly["market_change"], year - 1))

left, right = st.columns(2)

# Trend: this year vs last year (a line, so the axis may zoom).
with left, card("advisor-trend"):
    now = monthly_aum(scope_year)
    ly = monthly_aum(scope[scope["year"] == year - 1])
    yoy = split["aum_yoy_pct"]
    if pd.isna(split["ending_aum_ly"]) or pd.isna(yoy):   # no usable prior year
        title = f"{who}: AUM by month, {year}"
    else:
        title = f"{who}: AUM {'up' if yoy >= 0 else 'down'} {pct(abs(yoy))} on {year - 1}"
    card_title(title, "Ending AUM by month" + ("" if ly.empty else f"; dashed = {year - 1}"))
    fig = go.Figure()
    if not ly.empty:
        fig.add_scatter(x=[MONTH_NAMES[m.month - 1] for m in ly["month"]], y=ly["ending_aum"],
                        name=str(year - 1), mode="lines",
                        line={"color": MUTED, "dash": "dash", "width": 2},
                        hovertemplate="%{x}: %{y:$,.0f}<extra></extra>")
    fig.add_scatter(x=[MONTH_NAMES[m.month - 1] for m in now["month"]], y=now["ending_aum"],
                    name=str(year), mode="lines+markers", line={"color": ACCENT, "width": 3},
                    hovertemplate="%{x}: %{y:$,.0f}<extra></extra>")
    style_fig(fig, height=360)
    fig.update_yaxes(tickprefix="$")
    st.plotly_chart(fig, width="stretch")

# Top 10 clients by Ending AUM.
with right, card("top10"):
    top10 = client_year_table(scope_snaps, year).head(10)
    if top10.empty:
        card_title(f"Top 10 clients by Ending AUM, {year}")
        st.info("No clients for this selection.")
    else:
        card_title(f"Top 10 clients by Ending AUM, {year}",
                   f"Together {money(top10['ending_aum'].sum())}")
        top10 = top10.assign(aum_yoy=top10["aum_yoy_pct"] * 100)
        st.dataframe(
            top10[["client_label", "region", "ending_aum", "aum_yoy"]],
            hide_index=True,
            width="stretch",
            column_config={
                "client_label": st.column_config.TextColumn("Client"),
                "region": st.column_config.TextColumn("Region"),
                "ending_aum": st.column_config.NumberColumn("Ending AUM", format="dollar"),
                "aum_yoy": st.column_config.NumberColumn("AUM YoY", format="%+.1f%%"),
            },
        )
