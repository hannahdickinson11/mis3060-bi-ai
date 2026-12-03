"""Data layer for the Wildcat Capital Insights app.

Reads the six Wildcat CSV files and builds the two tables the app's pages use:

* build_monthly(): one row per month x client tier x advisor (4,500 rows).
  Used by Growth Overview and Advisor Explorer.
* client_snapshots(): one row per client x month, with names and labels.
  Used by the top-10 table and Client Explorer.

There is no Streamlit code here. streamlit_app.py calls these through a
cached wrapper (@st.cache_data), so the CSVs are read only once.
"""

from pathlib import Path

import pandas as pd

# This file sits in hw08/wildcat/, so go up ONE folder (to hw08/) before
# adding data/wildcat. Built from this file's location, so it works on any
# computer, including Streamlit Community Cloud.
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

# The six files we need, and which columns in each are dates.
TABLE_DATE_COLUMNS = {
    "dim_client": [],
    "dim_advisor": [],
    "dim_benchmark": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Read the six CSV files into a dictionary keyed by file name (no .csv)."""
    tables = {}
    for name, date_cols in TABLE_DATE_COLUMNS.items():
        tables[name] = pd.read_csv(DATA_DIR / f"{name}.csv", parse_dates=date_cols)

    # Full names, e.g. "Danielle Johnson".
    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    clients = tables["dim_client"]
    clients["client_name"] = clients["first_name"] + " " + clients["last_name"]

    return tables


def build_monthly(tables):
    """Return one row per month x client_tier x advisor_id (4,500 rows).

    Columns: month, year, client_tier, advisor_id, advisor, region,
    ending_aum, clients, fees, fee_basis, net_flows, alpha_num, alpha_den.

    Business rules:
    * AUM is a balance. It is summed across clients within one month here,
      and must never be summed across months.
    * alpha_num = sum(aum x active_alpha_ytd) and alpha_den = sum(aum), both
      counting only rows with is_return_suspect = 0.
    """
    client_tier = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots -> ending AUM, number of clients and the two alpha parts.
    snap = tables["fact_portfolio_snapshot"].merge(client_tier, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    clean = snap["is_return_suspect"] == 0
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(clean, 0.0)
    snap["alpha_den"] = snap["aum"].where(clean, 0.0)
    snap_monthly = snap.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"),
        alpha_den=("alpha_den", "sum"),
    )

    # b. Fees -> total fees and the AUM they were charged on.
    fees = tables["fact_fees"].merge(client_tier, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    fee_monthly = fees.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    )

    # c. Transactions -> net flows (deposits minus withdrawals ONLY).
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    txn = txn.merge(client_tier, on="client_id", how="left")
    # First day of the month, same date type as snapshot_date and fee_date.
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["signed_amount"] = txn["amount"].where(txn["txn_type"] == "Deposit", -txn["amount"])
    flow_monthly = txn.groupby(KEYS, as_index=False).agg(
        net_flows=("signed_amount", "sum"),
    )

    # d. Combine a, b and c; keep every row that appears in any of them.
    monthly = (
        snap_monthly
        .merge(fee_monthly, on=KEYS, how="outer")
        .merge(flow_monthly, on=KEYS, how="outer")
    )
    number_cols = ["ending_aum", "clients", "fees", "fee_basis", "net_flows",
                   "alpha_num", "alpha_den"]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    monthly = monthly.merge(advisors, on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year

    columns = [
        "month", "year", "client_tier", "advisor_id", "advisor", "region",
        "ending_aum", "clients", "fees", "fee_basis", "net_flows",
        "alpha_num", "alpha_den",
    ]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


def client_snapshots(tables):
    """Return one row per client x month, with name, tier, risk profile,
    advisor, region and benchmark name (for the client-level views).
    """
    clients = tables["dim_client"][
        ["client_id", "client_name", "client_tier", "risk_profile"]
    ]
    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    benchmarks = tables["dim_benchmark"][["benchmark_id", "name"]].rename(
        columns={"name": "benchmark"}
    )

    snap = tables["fact_portfolio_snapshot"][
        ["client_id", "advisor_id", "benchmark_id", "snapshot_date", "aum",
         "return_ytd", "benchmark_return_ytd", "active_alpha_ytd",
         "is_return_suspect"]
    ].rename(columns={"snapshot_date": "month"})

    out = (
        snap
        .merge(clients, on="client_id", how="left")
        .merge(advisors, on="advisor_id", how="left")
        .merge(benchmarks, on="benchmark_id", how="left")
    )
    out["year"] = out["month"].dt.year
    # Readable label for drop-downs, e.g. "Jacob Lee (#2008)", as in Power BI.
    out["client_label"] = out["client_name"] + " (#" + out["client_id"].astype(str) + ")"

    columns = [
        "month", "year", "client_id", "client_name", "client_label",
        "client_tier", "risk_profile", "advisor_id", "advisor", "region",
        "benchmark", "aum", "return_ytd", "benchmark_return_ytd",
        "active_alpha_ytd", "is_return_suspect",
    ]
    return out[columns].sort_values(["client_id", "month"]).reset_index(drop=True)
