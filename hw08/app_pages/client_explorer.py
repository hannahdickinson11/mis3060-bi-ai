"""Client Explorer: new page (no Power BI equivalent).

Question: Which clients match my criteria, and is a given client's portfolio
beating its benchmark?
"""

import math

import plotly.graph_objects as go
import streamlit as st

from app_shared import (ACCENT, MONTH_NAMES, MUTED, apply_filters, card,
                        card_title, esc, filter_caption, filters, keep_valid,
                        load_data, pct_delta, pts_delta, stop_if_empty,
                        style_fig)
from wildcat.metrics import client_year_table, money, pct

monthly, snaps = load_data()
year, _, _ = filters()
scope = apply_filters(snaps)                 # shared tier/region filters, all years

st.title("Client Explorer", anchor=False)
filter_caption()
stop_if_empty(scope[scope["year"] == year], f"{year} with these tiers and regions")

clients = client_year_table(scope, year)

# --- Page filters (this page only) ------------------------------------------------
all_risk = sorted(snaps["risk_profile"].dropna().unique())
max_m = max(1.0, float(math.ceil(clients["ending_aum"].max() / 1e6)))   # top of slider, $M (never 0)

# Remember choices between reruns, but reset any that no longer fit the data.
st.session_state.setdefault("risk", all_risk)
st.session_state.setdefault("exclude_suspect", True)
low, high = st.session_state.get("aum_range", (0.0, max_m))
if not (0.0 <= low <= high <= max_m):
    low, high = 0.0, max_m
st.session_state["aum_range"] = (low, high)

with card("client-filters"):
    card_title("Find clients")
    st.pills("Risk profile", all_risk, selection_mode="multi", key="risk")
    f1, f2 = st.columns([3, 1])
    f1.slider("Ending AUM range", 0.0, max_m, step=1.0, format="$%.0fM", key="aum_range")
    f2.toggle("Exclude suspect returns", key="exclude_suspect",
              help="Drops clients with any month flagged is_return_suspect = 1 in this year.")

risk = st.session_state.get("risk") or []
low, high = st.session_state["aum_range"]
exclude = st.session_state["exclude_suspect"]

shown = clients[
    clients["risk_profile"].isin(risk)
    & clients["ending_aum"].between(low * 1e6, high * 1e6)
]
if exclude:
    shown = shown[shown["has_suspect_return"] == 0]

if shown.empty:
    st.warning("No clients match these filters. Widen the AUM range or switch on more risk profiles.")
    st.stop()

# --- Summary: one short insight title, then the numbers as cards --------------------
beat = int((shown["active_alpha_ytd"] > 0).sum())
share = beat / len(shown)
st.markdown(f"#### {share:.0%} of matching clients beat their benchmark in {year}")

aum_now = shown["ending_aum"].sum()
aum_ly = shown["ending_aum_ly"].sum()          # same clients, a year earlier (new clients = 0)
k1, k2, k3 = st.columns(3)
k1.metric("Clients matching", f"{len(shown):,}",
          help="Clients that pass the sidebar and page filters.")
k2.metric("Beat their benchmark", f"{beat:,}", delta=f"{share:.0%} of clients",
          delta_color="off", delta_arrow="off", help="Clients whose YTD return is above their benchmark's.")
k3.metric("AUM of these clients", money(aum_now),
          delta=pct_delta(aum_now, aum_ly if aum_ly > 0 else float("nan"), year - 1),
          help="Ending AUM of the matching clients, vs the same clients a year earlier.")
st.caption(esc(f"Page filters: risk {'All' if set(risk) == set(all_risk) else ', '.join(risk)} · "
               f"AUM ${low:.0f}M–${high:.0f}M · suspect returns "
               f"{'excluded' if exclude else 'included'}"))

# --- Client list + download ----------------------------------------------------------
# Tier is left out (it's a sidebar filter) so every column fits without scrolling.
table = shown[["client_label", "risk_profile", "advisor", "region", "benchmark",
               "ending_aum", "aum_yoy_pct", "return_ytd", "benchmark_return_ytd",
               "active_alpha_ytd"]].copy()
table["ending_aum"] = table["ending_aum"] / 1e6          # show as $82.4M
for col in ["aum_yoy_pct", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd"]:
    table[col] = table[col] * 100        # show as percent with a printf format

with card("client-list"):
    card_title("Client list", "Sorted by Ending AUM. Download keeps the raw numbers for Excel.")
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        height=360,
        column_config={
            "client_label": st.column_config.TextColumn("Client"),
            "risk_profile": st.column_config.TextColumn("Risk profile"),
            "advisor": st.column_config.TextColumn("Advisor"),
            "region": st.column_config.TextColumn("Region"),
            "benchmark": st.column_config.TextColumn("Benchmark"),
            "ending_aum": st.column_config.NumberColumn("Ending AUM", format="$%.1fM"),
            "aum_yoy_pct": st.column_config.NumberColumn("AUM YoY", format="%+.1f%%"),
            "return_ytd": st.column_config.NumberColumn("Return YTD", format="%+.2f%%"),
            "benchmark_return_ytd": st.column_config.NumberColumn("Benchmark YTD", format="%+.2f%%"),
            "active_alpha_ytd": st.column_config.NumberColumn("Alpha YTD", format="%+.2f%%"),
        },
    )
    csv = shown[["client_label", "client_tier", "risk_profile", "advisor", "region",
                 "benchmark", "ending_aum", "ending_aum_ly", "aum_yoy_pct", "return_ytd",
                 "benchmark_return_ytd", "active_alpha_ytd", "has_suspect_return"]]
    st.download_button("Download client list (CSV)", data=csv.to_csv(index=False),
                       file_name=f"wildcat_clients_{year}.csv", mime="text/csv",
                       icon=":material/download:")

# --- One client: return vs benchmark -------------------------------------------------
st.divider()
options = list(shown["client_label"])                # already sorted by Ending AUM
keep_valid("client", options)
label = st.selectbox("Client detail", options, key="client")

row = shown[shown["client_label"] == label].iloc[0]
history = scope[(scope["client_label"] == label) & (scope["year"] == year)].sort_values("month")
if exclude:
    history = history[history["is_return_suspect"] == 0]

gap = row["active_alpha_ytd"]
verb = "beat" if gap > 0 else "trailed"
st.markdown(esc(f"#### {row['client_label']} {verb} the {row['benchmark']} by "
                f"{abs(gap) * 100:.2f} pts in {year}"))
st.caption(f"{row['client_tier']} · {row['risk_profile']} · advisor {row['advisor']} "
           f"({row['region']})")

m = st.columns(4)
m[0].metric("Ending AUM", money(row["ending_aum"]),
            delta=pct_delta(row["ending_aum"], row["ending_aum_ly"], year - 1))
m[1].metric("Return YTD", pct(row["return_ytd"], 2),
            delta=pts_delta(row["return_ytd"], row["benchmark_return_ytd"], "benchmark"))
m[2].metric("Benchmark YTD", pct(row["benchmark_return_ytd"], 2),
            help=f"Year-to-date return of the {row['benchmark']}.")
m[3].metric("Alpha YTD", pct(gap, 2),
            help="Client return minus benchmark return, year to date.")

with card("client-chart"):
    card_title(f"Year-to-date return vs benchmark, {year}",
               f"Client in blue; {row['benchmark']} dashed")
    if history.empty:
        st.info("Every month for this client is flagged as a suspect return, so there is no "
                "chart. Switch off 'Exclude suspect returns' to see it.")
    else:
        x = [MONTH_NAMES[d.month - 1] for d in history["month"]]
        fig = go.Figure()
        fig.add_scatter(x=x, y=history["benchmark_return_ytd"], name=row["benchmark"],
                        mode="lines", line={"color": MUTED, "dash": "dash", "width": 2},
                        hovertemplate="%{x}: %{y:.2%}<extra>Benchmark</extra>")
        fig.add_scatter(x=x, y=history["return_ytd"], name="Client", mode="lines+markers",
                        line={"color": ACCENT, "width": 3},
                        hovertemplate="%{x}: %{y:.2%}<extra>Client</extra>")
        style_fig(fig, height=340)
        fig.update_yaxes(tickformat=".1%", zeroline=True)
        st.plotly_chart(fig, width="stretch")
