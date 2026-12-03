"""Tests for wildcat/metrics.py against my verified numbers.

Run from the hw08/ folder:   pytest -q

Where the expected values come from (no value here was produced by the app):
* A6  = hw06/reports/measure_reconciliation.csv  (Power BI DAX = pandas, all matched)
* A7  = hw07/reports/kpi_reconciliation.csv      (Power BI report = pandas, all matched)
* ICE = ice13_w1/check_data.py output, Checkpoint 2b (2024 firm KPIs)

The tests call the metrics module directly, never the Streamlit app.
"""

import math

import pandas as pd
import pytest

from wildcat.data import build_monthly, load_tables
from wildcat.metrics import (alpha_signal, effective_fee_rate_bps, ending_aum,
                             ending_clients, fee_yield_bps, growth_split,
                             money, net_flows, total_fees, weighted_alpha)

DOLLARS = 0.01          # currency must match to the cent
RATE = 1e-9             # ratios must match to 9 decimal places


@pytest.fixture(scope="module")
def tables():
    """The six CSVs, read once for the whole test file."""
    return load_tables()


@pytest.fixture(scope="module")
def monthly(tables):
    """The firm-level monthly table (month x tier x advisor)."""
    return build_monthly(tables)


@pytest.fixture(scope="module")
def y2024(monthly):
    """2024 only, all tiers and regions (the app's default filters)."""
    return monthly[monthly["year"] == 2024]


# --- 1. Firm-level 2024 KPIs (ICE 13 Checkpoint 2b; Ending AUM also A6/A7) ---------

def test_firm_2024_kpis(y2024):
    assert ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=DOLLARS)   # A6, A7
    assert total_fees(y2024) == pytest.approx(48_714_005.93, abs=DOLLARS)       # ICE
    assert net_flows(y2024) == pytest.approx(77_513_055.26, abs=DOLLARS)        # A7
    assert effective_fee_rate_bps(y2024) == pytest.approx(45.53, abs=0.005)     # ICE (45.5 bps)
    assert fee_yield_bps(y2024) == pytest.approx(43.154344109040835, abs=RATE)  # A6


# --- 2. The 2024 growth split (A7) -------------------------------------------------

def test_growth_split_2024(monthly):
    split = growth_split(monthly, 2024)
    assert split["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=DOLLARS)
    assert split["aum_yoy_pct"] == pytest.approx(0.19582957976434034, abs=RATE)
    assert split["market_change"] == pytest.approx(2_007_087_286.60, abs=DOLLARS)
    assert split["organic_growth_rate"] == pytest.approx(0.0072816590945543385, abs=RATE)
    # The split must add up: net flows + market change = change in AUM.
    assert split["net_flows"] + split["market_change"] == pytest.approx(
        split["ending_aum"] - split["ending_aum_ly"], abs=DOLLARS)


# --- 3. Segments: one client tier and one region (A6, A7) ------------------------

def test_hnw_tier_2024_matches_segment_detail_page(monthly):
    hnw = monthly[monthly["client_tier"] == "HNW"]
    hnw_2024 = hnw[hnw["year"] == 2024]
    assert ending_aum(hnw_2024) == pytest.approx(2_548_521_154.33, abs=DOLLARS)
    assert ending_clients(hnw_2024) == 687
    assert fee_yield_bps(hnw_2024) == pytest.approx(61.385719579402405, abs=1e-6)
    assert weighted_alpha(hnw_2024) == pytest.approx(0.013988042826855621, abs=RATE)
    assert alpha_signal(weighted_alpha(hnw_2024)) == "In line"
    split = growth_split(hnw, 2024)
    assert split["net_flows"] == pytest.approx(25_227_406.26, abs=DOLLARS)
    assert split["market_change"] == pytest.approx(393_139_597.65, abs=DOLLARS)


def test_northeast_region_2024(monthly):
    split = growth_split(monthly[monthly["region"] == "Northeast"], 2024)
    assert split["ending_aum"] == pytest.approx(4_530_738_631.38, abs=DOLLARS)
    assert split["net_flows"] == pytest.approx(32_200_393.44, abs=DOLLARS)
    assert split["market_change"] == pytest.approx(703_081_496.10, abs=DOLLARS)


# --- 4. Trap: AUM is a balance, not a flow -----------------------------------------

def test_trap_ending_aum_is_not_sum_of_monthly_aum(y2024):
    naive_sum = y2024["ending_aum"].sum()          # adds 12 month-ends together: wrong
    assert naive_sum == pytest.approx(135_459_843_783.73, abs=DOLLARS)   # A6 "AUM (naive SUM)"
    assert ending_aum(y2024) != pytest.approx(naive_sum)
    assert ending_aum(y2024) < naive_sum / 10       # off by roughly 12x, not by rounding


# --- 5. First year: no prior year means NaN, not zero --------------------------------

def test_first_year_has_no_prior_year(monthly):
    split = growth_split(monthly, 2020)
    assert split["ending_aum"] == pytest.approx(8_130_190_789.37, abs=DOLLARS)  # A6
    for key in ["ending_aum_ly", "aum_yoy_pct", "market_change", "organic_growth_rate"]:
        assert math.isnan(split[key]), f"{key} should be NaN in 2020, got {split[key]}"
    assert money(split["market_change"]) == "n/a"


# --- 6. Suspect returns are excluded from alpha --------------------------------------

def test_weighted_alpha_excludes_suspect_returns(tables, y2024):
    assert weighted_alpha(y2024) == pytest.approx(0.014479946800564277, abs=RATE)  # A6

    # Recompute WITH the suspect rows to prove the exclusion changes the answer.
    snaps = tables["fact_portfolio_snapshot"]
    dec = snaps[snaps["snapshot_date"] == pd.Timestamp("2024-12-01")]
    with_suspect = (dec["aum"] * dec["active_alpha_ytd"]).sum() / dec["aum"].sum()
    assert dec["is_return_suspect"].sum() > 0
    assert weighted_alpha(y2024) != pytest.approx(with_suspect, abs=1e-6)


def test_alpha_signal_thresholds():
    assert alpha_signal(0.028494) == "Outperforming"   # 2022 firm alpha (A6)
    assert alpha_signal(0.020) == "Outperforming"      # boundary counts
    assert alpha_signal(0.014480) == "In line"         # 2024 firm alpha (A6)
    assert alpha_signal(-0.020) == "Lagging"
    assert alpha_signal(float("nan")) == "n/a"


# --- 7. Formatting and table shape ---------------------------------------------------

def test_money_handles_negative_and_missing():
    assert money(12_729_572_078.86) == "$12.73B"
    assert money(-777_700_000) == "-$777.7M"      # 2022 Market Change: sign first
    assert money(float("nan")) == "n/a"           # not "$nanK"
    assert money(512_000) == "$512K"


def test_monthly_table_grain(monthly):
    assert len(monthly) == 4_500                  # 60 months x 3 tiers x 25 advisors
    assert not monthly.duplicated(["month", "client_tier", "advisor_id"]).any()
