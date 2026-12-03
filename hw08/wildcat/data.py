"""Wildcat Capital Insights: loading and shaping the data.

Two tables come out of this module:

* build_monthly()    -> firm view, one row per month / tier / advisor
                        (4,500 rows). Feeds Growth Overview and Advisor Explorer.
* client_snapshots() -> client view, one row per client per month, with
                        readable labels. Feeds the top-10 table and Client Explorer.

No Streamlit here: app_shared.load_data() wraps these in @st.cache_data,
so the raw CSVs are read once per session, not on every click.
"""

from pathlib import Path

import pandas as pd

# Location of the CSVs. This module lives in hw08/wildcat/, so .parent.parent
# is hw08/; from there the files are in data/wildcat/. Using __file__ keeps the
# path correct on my Mac and on Streamlit Community Cloud alike.
CSV_FOLDER = Path(__file__).resolve().parent.parent / "data" / "wildcat"

# Each source table, mapped to the columns pandas should read as dates.
SOURCES = {
    "dim_client": [],
    "dim_advisor": [],
    "dim_benchmark": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}

# Grain of the firm-level table.
GRAIN = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Load the six Wildcat CSVs into a dict, e.g. tables["fact_fees"]."""
    tables = {
        name: pd.read_csv(CSV_FOLDER / f"{name}.csv", parse_dates=dates)
        for name, dates in SOURCES.items()
    }

    # Display names used on every page.
    adv = tables["dim_advisor"]
    adv["advisor"] = adv["first_name"].str.cat(adv["last_name"], sep=" ")
    cli = tables["dim_client"]
    cli["client_name"] = cli["first_name"].str.cat(cli["last_name"], sep=" ")
    return tables


def build_monthly(tables):
    """Firm-level table: one row per month / client tier / advisor (4,500 rows).

    Columns: month, year, client_tier, advisor_id, advisor, region,
    ending_aum, clients, fees, fee_basis, net_flows, alpha_num, alpha_den.

    Rules baked in:
    * ending_aum adds up clients inside a single month. Because AUM is a
      balance, the KPI functions never add months together.
    * alpha_num (AUM x active alpha) and alpha_den (AUM) only count snapshot
      rows where is_return_suspect == 0, so suspect returns can't move alpha.
    """
    tier_lookup = tables["dim_client"][["client_id", "client_tier"]]

    # 1) Portfolio snapshots: balances plus the two halves of weighted alpha.
    # The CSV already has an integer "month" (1-12) column; drop it so the
    # snapshot date can take the name "month" without creating a duplicate.
    snaps = (tables["fact_portfolio_snapshot"]
             .drop(columns=["month", "year"])
             .merge(tier_lookup, on="client_id", how="left")
             .rename(columns={"snapshot_date": "month"}))
    trusted = snaps["is_return_suspect"].eq(0)
    snaps["alpha_num"] = (snaps["aum"] * snaps["active_alpha_ytd"]).where(trusted, 0.0)
    snaps["alpha_den"] = snaps["aum"].where(trusted, 0.0)
    balances = (
        snaps.groupby(GRAIN, as_index=False)
        .agg(ending_aum=("aum", "sum"),
             clients=("client_id", "nunique"),
             alpha_num=("alpha_num", "sum"),
             alpha_den=("alpha_den", "sum"))
    )

    # 2) Fees: dollars billed and the AUM they were billed on.
    fee_rows = tables["fact_fees"].merge(tier_lookup, on="client_id", how="left")
    fee_totals = (
        fee_rows.rename(columns={"fee_date": "month"})
        .groupby(GRAIN, as_index=False)
        .agg(fees=("amount", "sum"), fee_basis=("aum_basis", "sum"))
    )

    # 3) Cash movements: only Deposits (+) and Withdrawals (-) count as flows.
    cash = tables["fact_transactions"]
    cash = cash.loc[cash["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    cash = cash.merge(tier_lookup, on="client_id", how="left")
    # Snap each trade date to the 1st of its month to line up with the other facts.
    cash["month"] = cash["txn_date"].dt.to_period("M").dt.to_timestamp()
    direction = cash["txn_type"].map({"Deposit": 1, "Withdrawal": -1})
    cash["flow"] = cash["amount"] * direction
    flow_totals = cash.groupby(GRAIN, as_index=False).agg(net_flows=("flow", "sum"))

    # 4) Stitch the three together (outer joins so no month/group is lost).
    firm = balances.merge(fee_totals, on=GRAIN, how="outer").merge(flow_totals, on=GRAIN, how="outer")
    measures = ["ending_aum", "clients", "fees", "fee_basis", "net_flows",
                "alpha_num", "alpha_den"]
    firm[measures] = firm[measures].fillna(0)
    firm["clients"] = firm["clients"].astype(int)

    firm = firm.merge(tables["dim_advisor"][["advisor_id", "advisor", "region"]],
                      on="advisor_id", how="left")
    firm["year"] = firm["month"].dt.year

    ordered = ["month", "year", "client_tier", "advisor_id", "advisor", "region"] + measures
    return firm[ordered].sort_values(GRAIN, ignore_index=True)


def client_snapshots(tables):
    """Client-level table: one row per client per month, with name, tier,
    risk profile, advisor, region and benchmark name.
    """
    who = tables["dim_client"][["client_id", "client_name", "client_tier", "risk_profile"]]
    adv = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    bench = tables["dim_benchmark"][["benchmark_id", "name"]].rename(columns={"name": "benchmark"})

    keep = ["client_id", "advisor_id", "benchmark_id", "snapshot_date", "aum",
            "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]
    rows = (
        tables["fact_portfolio_snapshot"][keep]
        .rename(columns={"snapshot_date": "month"})
        .merge(who, on="client_id", how="left")
        .merge(adv, on="advisor_id", how="left")
        .merge(bench, on="benchmark_id", how="left")
    )
    rows["year"] = rows["month"].dt.year
    # Same label style as the Power BI table, e.g. "Jacob Lee (#2008)".
    rows["client_label"] = rows["client_name"] + " (#" + rows["client_id"].astype(str) + ")"

    ordered = ["month", "year", "client_id", "client_name", "client_label",
               "client_tier", "risk_profile", "advisor_id", "advisor", "region",
               "benchmark", "aum", "return_ytd", "benchmark_return_ytd",
               "active_alpha_ytd", "is_return_suspect"]
    return rows[ordered].sort_values(["client_id", "month"], ignore_index=True)
