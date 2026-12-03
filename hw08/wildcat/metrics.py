"""KPI functions for the Wildcat Capital Insights app.

Each function takes an already-filtered DataFrame and returns a number (or a
small table). They mirror my Assignment 6 measures, the same ones behind my
Assignment 7 Power BI report.

Business rules used everywhere in this file:
* AUM, clients and alpha are BALANCES: take the last month only, never sum
  across months.
* Fees and net flows are FLOWS: sum them.
* Rates are recomputed from sums, never averaged.
* A year with no prior year (2020) gives NaN for prior-year measures, not 0.

There is no Streamlit code in this file, so pytest can test it directly.
"""

import math

import pandas as pd

NAN = float("nan")

# Alpha Signal thresholds (same as Assignment 7).
ALPHA_OUTPERFORM = 0.02   # weighted alpha >= +2.0%  -> "Outperforming"
ALPHA_LAG = -0.02         # weighted alpha <= -2.0%  -> "Lagging"

# Advisor flag: fee-rate gap vs firm, in bps.
FEE_GAP_FLAG_BPS = 3.0


def _divide(num, den):
    """num / den, or NaN when den is 0 or missing."""
    if den == 0 or pd.isna(den) or pd.isna(num):
        return NAN
    return num / den


def _last_month_rows(df):
    """Rows of df in its last month that has AUM above 0 (empty if none)."""
    with_aum = df[df["ending_aum"] > 0]
    if with_aum.empty:
        return df.iloc[0:0]
    return df[df["month"] == with_aum["month"].max()]


# ---------------------------------------------------------------------------
# Measures from ICE 13
# ---------------------------------------------------------------------------

def ending_aum(df):
    """AUM summed across rows in the last month of df (a balance); NaN if no AUM."""
    rows = _last_month_rows(df)
    return NAN if rows.empty else rows["ending_aum"].sum()


def total_fees(df):
    """Total fee dollars in df (a flow: summed)."""
    return df["fees"].sum()


def net_flows(df):
    """Deposits minus withdrawals in df (a flow: summed)."""
    return df["net_flows"].sum()


def effective_fee_rate_bps(df):
    """Annualized fee rate in bps: sum(fees) x 12 x 10,000 / sum(fee_basis)."""
    return _divide(df["fees"].sum() * 12 * 10_000, df["fee_basis"].sum())


# ---------------------------------------------------------------------------
# New measures
# ---------------------------------------------------------------------------

def ending_clients(df):
    """Number of clients in the last month of df (a balance); NaN if no AUM."""
    rows = _last_month_rows(df)
    return NAN if rows.empty else rows["clients"].sum()


def avg_aum_per_client(df):
    """Ending AUM / Ending Clients, both from the same (last) month."""
    return _divide(ending_aum(df), ending_clients(df))


def fee_yield_bps(df):
    """Fee yield in bps: sum(fees) x 12 x 10,000 / sum of monthly AUM."""
    return _divide(df["fees"].sum() * 12 * 10_000, df["ending_aum"].sum())


def growth_split(df, year):
    """Split year's AUM change into Net Flows and Market Change.

    df must hold ALL years (filtered by tier/region only), so the prior year
    can be found. Returns a dict with ending_aum, ending_aum_ly, aum_yoy_pct,
    net_flows, market_change and organic_growth_rate. Market Change =
    (Ending AUM - Ending AUM LY) - Net Flows; Organic Growth Rate =
    Net Flows / Ending AUM LY. With no prior year, the LY-based values are NaN.
    """
    this_year = df[df["year"] == year]
    last_year = df[df["year"] == year - 1]

    end = ending_aum(this_year)
    end_ly = ending_aum(last_year)       # NaN when there is no prior year
    flows = net_flows(this_year)

    return {
        "ending_aum": end,
        "ending_aum_ly": end_ly,
        "aum_yoy_pct": _divide(end - end_ly, end_ly),
        "net_flows": flows,
        "market_change": (end - end_ly) - flows,   # NaN propagates from end_ly
        "organic_growth_rate": _divide(flows, end_ly),
    }


def weighted_alpha(df):
    """AUM-weighted active alpha at the last month: sum(alpha_num) / sum(alpha_den), suspect returns excluded."""
    rows = _last_month_rows(df)
    if rows.empty:
        return NAN
    return _divide(rows["alpha_num"].sum(), rows["alpha_den"].sum())


def alpha_signal(alpha):
    """Label an alpha value: >= +2% Outperforming, <= -2% Lagging, else In line."""
    if pd.isna(alpha):
        return "n/a"
    if alpha >= ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


# ---------------------------------------------------------------------------
# Small tables (still plain pandas, no Streamlit)
# ---------------------------------------------------------------------------

def advisor_scorecard(year_df):
    """One row per advisor for one year: Ending AUM, clients, fee rate, gap vs firm (bps) and a flag."""
    firm_rate = effective_fee_rate_bps(year_df)
    rows = []
    for (advisor_id, advisor, region), g in year_df.groupby(
        ["advisor_id", "advisor", "region"]
    ):
        rate = effective_fee_rate_bps(g)
        gap = rate - firm_rate
        if pd.isna(gap):
            flag = "n/a"
        elif gap <= -FEE_GAP_FLAG_BPS:
            flag = "Below firm"
        elif gap >= FEE_GAP_FLAG_BPS:
            flag = "Above firm"
        else:
            flag = "In line"
        rows.append({
            "advisor_id": advisor_id,
            "advisor": advisor,
            "region": region,
            "ending_aum": ending_aum(g),
            "clients": ending_clients(g),
            "fee_rate_bps": rate,
            "gap_vs_firm_bps": gap,
            "flag": flag,
        })
    table = pd.DataFrame(rows)
    if table.empty:
        return table
    return table.sort_values("ending_aum", ascending=False).reset_index(drop=True)


def client_year_table(snaps, year):
    """One row per client: Ending AUM in year, Ending AUM LY and AUM YoY % (from client snapshots)."""
    def last_aum(rows):
        if rows.empty:
            return pd.Series(dtype=float)
        last = rows[rows["month"] == rows["month"].max()]
        return last.groupby("client_id")["aum"].sum()

    this_year = snaps[snaps["year"] == year]
    if this_year.empty:
        return pd.DataFrame()
    end = last_aum(this_year)
    end_ly = last_aum(snaps[snaps["year"] == year - 1])

    # Labels from each client's last row in the year.
    labels = (
        this_year.sort_values("month")
        .groupby("client_id")
        .last()[["client_label", "client_tier", "risk_profile", "advisor",
                 "region", "benchmark"]]
    )
    table = labels.join(end.rename("ending_aum"), how="inner")
    table = table.join(end_ly.rename("ending_aum_ly"), how="left")
    table["aum_yoy_pct"] = (table["ending_aum"] - table["ending_aum_ly"]) / table["ending_aum_ly"]
    return table.reset_index().sort_values("ending_aum", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Number formats
# ---------------------------------------------------------------------------

def money(x):
    """Format dollars as $12.73B, $48.7M or $512K; sign first (-$1.2M); NaN -> n/a."""
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:.1f}M"
    return f"{sign}${x / 1e3:.0f}K"


def pct(x, digits=1):
    """Format a ratio as a percent, e.g. 0.196 -> 19.6%; NaN -> n/a."""
    return "n/a" if pd.isna(x) else f"{x * 100:.{digits}f}%"


def bps(x):
    """Format a rate already in bps, e.g. 61.39 bps; NaN -> n/a."""
    return "n/a" if pd.isna(x) else f"{x:.2f} bps"
