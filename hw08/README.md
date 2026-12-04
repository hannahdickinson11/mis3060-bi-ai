# HW8: Wildcat Capital Insights (Streamlit)

**Live app: https://wildcat-insights-hannah.streamlit.app/**

MIS3060 Business Intelligence with AI · Hannah Dickinson · Villanova University

> "Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."

This app rebuilds my Assignment 7 Power BI report as a multi-page Streamlit app on the Wildcat Capital Clean data. It adds advisor and client drill-downs, keeps the KPI logic in a tested Python module, and is deployed publicly on Streamlit Community Cloud. The design spec is in [`spec.md`](spec.md).

---

## Pages

| Page | Question it answers | Power BI (Assignment 7) |
|---|---|---|
| **Growth Overview** | Where did this year's AUM growth come from, net flows or market change, and which tiers and regions drove it? | **Replaces** page 1, *Growth Drivers*: same KPIs, waterfall, and tier and region splits, plus an AUM trend |
| **Advisor Explorer** | Which advisors are above or below the firm on fee rate, and what does one advisor's book look like? | **Extends** page 2, *Segment Detail*. With Tier = HNW and the advisor set to "All advisors (firm)", it shows the same numbers. Adds a scorecard for all 25 advisors and a drill into each one |
| **Client Explorer** | Which clients match my criteria, and is a given client beating its benchmark? | **New.** Risk / AUM / suspect-return filters, a client list with CSV download, and a return-vs-benchmark detail |
| **About** | How is each KPI defined, what are the data's limits, and what does the audited summary say? | **New.** KPI definitions, data limitations, and the AI-assisted, audited summary |

Shared sidebar filters apply to every page and are kept in `st.session_state` (with `key=`) when you switch pages: **Year** (slider), **Client tier** and **Region** (pills). Every page shows a caption with the active filters. If a filter combination has no data, the page shows a warning and stops, instead of a traceback or an empty chart.

## Project structure

```
hw08/
├── streamlit_app.py        # entry point: page config, card styles, shared sidebar, st.navigation
├── app_shared.py           # cached data load, filter helpers, cards, chart style
├── app_pages/              # growth_overview.py · advisor_explorer.py · client_explorer.py · about.py
├── wildcat/
│   ├── data.py             # load_tables(), build_monthly() (4,500 rows), client_snapshots()
│   └── metrics.py          # KPI functions: no Streamlit code
├── tests/test_metrics.py   # 10 pytest tests against Assignment 6/7 verified values
├── conftest.py             # empty: lets pytest import wildcat/
├── data/wildcat/*.csv      # the six Wildcat Capital Clean tables
├── design/                 # Assignment 7 page screenshots + side-by-side image
├── screenshots/            # each app page with the 2024 default filters
├── content/ai_summary.md   # static, audited AI-assisted summary (About page)
├── .streamlit/config.toml  # theme (a copy also sits at the repo root for Community Cloud)
├── requirements.txt
├── spec.md
└── claude/ai_use_log.md
```

## Run it locally

```bash
cd mis3060-bi-ai/hw08
python -m venv .venv && source .venv/bin/activate     # optional
pip install -r requirements.txt
streamlit run streamlit_app.py
```

All file paths are built from `Path(__file__)`, so the app runs from any folder and on Community Cloud.

## Tests

```bash
cd mis3060-bi-ai/hw08
pip install pytest        # once; pytest is for local testing only, so it is not in requirements.txt
pytest -q
```

Output (December 3, 2026):

```
..........                                                                  [100%]
10 passed in 0.63s
```

| Test | What it checks | Source of the expected value |
|---|---|---|
| `test_firm_2024_kpis` | Ending AUM, Total Fees, Net Flows, Effective Fee Rate, Fee Yield | A6 / A7 / ICE 13 Checkpoint 2b |
| `test_growth_split_2024` | Ending AUM LY, AUM YoY %, Market Change, Organic Growth; flows + market = AUM change | A6 / A7 |
| `test_hnw_tier_2024_matches_segment_detail_page` | HNW Ending AUM, clients, fee yield, alpha, signal, net flows, market change | A6 / A7 |
| `test_northeast_region_2024` | Northeast Ending AUM, net flows, market change | A7 |
| `test_trap_ending_aum_is_not_sum_of_monthly_aum` | **Trap:** adding 12 months of AUM gives $135.46B, not $12.73B | A6 "AUM (naive SUM)" |
| `test_first_year_has_no_prior_year` | **First year:** 2020 prior-year measures are NaN and shown as "n/a", never 0 | A6 |
| `test_weighted_alpha_excludes_suspect_returns` | Alpha = 1.448%, and differs when suspect rows are included | A6 |
| `test_alpha_signal_thresholds` | ±2% thresholds, including the boundary | A6 |
| `test_money_handles_negative_and_missing` | `-$777.7M` (sign first) and `n/a` (not `$nanK`) | — |
| `test_monthly_table_grain` | 4,500 rows, no duplicate month / tier / advisor | ICE 13 |

To check that the tests can actually fail, I broke the code on purpose three ways: summing AUM across months (6 tests failed), including suspect returns (1 failed), and returning 0 for 2020 (1 failed).

## Reconciliation: app vs. Assignment 6 vs. Power BI

Same filters everywhere: **Year 2024, all tiers, all regions** (the app's defaults). The HNW row uses Tier = HNW, which is the Power BI *Segment Detail* drill-through.

| On-screen number (app page) | Streamlit app | Assignment 6 verified (`hw06/reports/measure_reconciliation.csv`) | Assignment 7 Power BI (`hw07/reports/kpi_reconciliation.csv`) | Match |
|---|---|---|---|---|
| Ending AUM (Growth Overview card) | $12.73B | 12,729,572,078.86 | 12,729,572,078.86 | ✅ |
| Market Change (Growth Overview card) | $2.01B | (Ending AUM − LY) − Net Flows = 2,007,087,286.60 | 2,007,087,286.60 | ✅ |
| Organic Growth (Growth Overview card) | 0.73% | 0.7282% | 0.7282% | ✅ |
| HNW Fee Yield (Advisor Explorer, Tier = HNW) | 61.39 bps | 61.3857 | 61.39 bps | ✅ |

The side-by-side image [`design/side_by_side_growth.png`](design/side_by_side_growth.png) shows the Power BI *Growth Drivers* page next to the Streamlit Growth Overview with the same filters.

## Deployment

- Streamlit Community Cloud, main file `hw08/streamlit_app.py`, Python 3.13, public.
- `requirements.txt` lists every package the app imports: `streamlit>=1.68`, `pandas>=2.0`, `plotly>=5.20`. 1.68 is needed for `st.metric(delta_arrow=...)`.
- Community Cloud only reads `.streamlit/config.toml` from the **repo root**, so the theme is copied to `mis3060-bi-ai/.streamlit/config.toml`.
- The repo's root `.gitignore` ignores `*.csv`, so I added `!hw08/data/wildcat/*.csv`. Without it, the data files would not be on GitHub and the deployed app would fail with `FileNotFoundError`.
- `.gitignore` keeps `.venv/` and `__pycache__/` out of the repo.

## Claude Code review

I ran Claude Code in VS Code on the whole `hw08/` folder and asked it to check (1) balances vs. flows, (2) caching, (3) empty states and (4) deployment readiness. It read every file, ran the 10 tests (all passed), and loaded every page headlessly with Streamlit's `AppTest` under **328 page × filter combinations**: no tiers, no regions, every year, every tier/region pair, no risk profiles, and every advisor in 2020 and 2024. None raised an exception or showed "nan".

**What passed:** Ending AUM, clients and alpha use the last month only, while fees and net flows are summed, and rates are recomputed from sums. There is one `@st.cache_data` loader (cold load 0.22 s, about 8 ms after that). Every page warns and stops cleanly when the filters leave no data. Paths are built from `__file__`, and the CSVs are committed.

| # | Finding (file) | Decision | Reason / what I did |
|---|---|---|---|
| 1 | Repo-root `.streamlit/config.toml` was not committed, so the deployed app used the default theme | **Fix** | Committed `mis3060-bi-ai/.streamlit/config.toml`. Community Cloud only reads the root copy |
| 2 | Fee Yield is the only place AUM is added across months (`metrics.py`, `fee_yield_bps`) | **Fix (docstring)** | The math is correct: Σ fees × 12 ÷ Σ monthly AUM is the fee rate on *average* AUM. The docstring now says so, so it isn't mistaken for the "summed balance" trap |
| 3 | "Ending" means the last month of each group, not of the year (`metrics.py`, `_last_month_rows`) | **Won't fix** | Every tier × advisor has all 60 months (4,500 = 60 × 3 × 25), so each group's last month is always December |
| 4 | Clients who leave mid-year drop out of the Client Explorer for that year (`metrics.py`, `client_year_table`) | **Fix (documented)** | Matches the balance rule (no December AUM). Added to *Data limitations* on the About page (162 client-years) |
| 5 | Advisor trend title could read "down n/a" if the prior year has rows but no AUM (`advisor_explorer.py`) | **Fix** | Now checks `pd.isna(ending_aum_ly)`, like the Growth Overview |
| 6 | Ending Clients and Fee Yield cards would show "nan" instead of "n/a" (`advisor_explorer.py`) | **Fix** | Now use the NaN-safe `bps()` formatter and a NaN check |
| 7 | AUM slider would crash if the top client's AUM were $0 (`client_explorer.py`) | **Fix** | `max_m = max(1.0, …)`. This can't happen with the current data, but the guard costs nothing |
| 8 | No upper bound on `streamlit>=1.68` (`requirements.txt`) | **Won't fix** | An upper bound would block future security fixes. The minimum is the version the app needs (`delta_arrow`) |
| 9 | Old untracked `gitignore` (no dot) at the repo root; byte-order mark in `hw08/.gitignore` | **Won't fix** | Outside the app and harmless. `git check-ignore` confirms the rules still work |
| 10 | `content/ai_summary.md` didn't exist yet | **Fixed** | Added in Part F.3 and committed |

After the fixes, `pytest -q` still shows `10 passed`, and the HNW numbers are unchanged (687 clients, 61.39 bps).

## Known limitations

- **Synthetic data:** Wildcat Capital is a fictional firm built for the course.
- **Market Change is not pure market return.** It is the AUM change that net flows don't explain, so it also includes fees and other cash effects.
- **Suspect returns** (3,875 snapshot rows, about 3%) are left out of AUM-weighted alpha. The client list can also hide clients with any suspect month. Their AUM still counts in AUM totals.
- **2020 has no prior year,** so the Growth Overview shows its KPIs and trend but no flows-vs-market split.
- **Risk profile** is a Client Explorer filter only. The firm-level table (month × tier × advisor) has no risk-profile column; see `spec.md`.
- **Advisor flag threshold (±3 bps)** is my own choice. At ±5 bps only 1 of 25 advisors was flagged in 2024.
- **Community Cloud apps sleep** after a period of inactivity. The first visit wakes the app, which takes about 30 seconds.
