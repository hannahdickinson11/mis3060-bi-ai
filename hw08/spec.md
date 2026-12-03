# HW8 App Spec: Wildcat Capital Insights (Streamlit)

**Managing director's request:** "Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."

The app rebuilds my Assignment 7 Power BI report (`hw07/dashboard/hw07.pbix`) as a multi-page Streamlit app and extends it with advisor and client drill-downs. The KPI numbers must match my Assignment 6/7 verified values (`hw07/reports/kpi_reconciliation.csv`).

---

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** | Managing director, leadership team | *Where did this year's AUM growth come from: new money (net flows) or market change, and which tiers and regions drove it?* |
| **Advisor Explorer** | Managing director, regional heads, advisors | *Which advisors are above or below the firm on fee rate, and what does one advisor's book look like?* |
| **Client Explorer** | Advisors, client-service staff | *Which clients match my criteria, and is a given client's portfolio beating its benchmark?* |
| **About** | Anyone who needs to trust the numbers | *How is each KPI defined, what are the data's limits, and what does the audited summary say?* |

---

## 2. Design from Power BI

Screenshots of the Assignment 7 report are in `design/`:
- `a7_page1_growth_drivers.png`: report page "Growth Drivers"
- `a7_page2_segment_detail.png`: report page "Segment Detail" (drill-through, shown for HNW)

The report also has a hidden tooltip page, "TT Segment". It isn't migrated as a page. Plotly hover tooltips do the same job.

**Legend:** **Same** = rebuilt as in Power BI · **ADD** = new in Streamlit · **CHANGE** = different from Power BI (reason given)

### Report page 1, "Growth Drivers" → app page **Growth Overview**

| # | Power BI visual | Streamlit element | Status |
|---|---|---|---|
| P1-0 | Report page | `st.Page("app_pages/growth_overview.py")` | Same |
| P1-1 | Insight title ("Market change drove 96% of 2024's $2.08B AUM growth") | `st.subheader(...)` built from the numbers, so it stays true for any year and filter | Same (the title is computed, never typed in) |
| P1-2 | Market Change definition text box | `st.caption(...)` | Same |
| P1-3 | Year slicer | Sidebar `st.select_slider("Year")`, shared by all pages | **CHANGE:** a slider is faster than a drop-down for 5 ordered years |
| P1-4 | Risk Profile slicer | Moved to the **Client Explorer** page filters | **CHANGE:** risk profile is a client attribute. The aggregated table (month × tier × advisor) has no risk-profile column, and adding one would multiply its rows. It belongs on the client-grain page. |
| P1-5 | KPI cards: Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate | `st.metric` × 4: Ending AUM (with the YoY % as its delta), Net Flows, Market Change, Organic Growth | Same values. YoY % is shown as the delta arrow on the Ending AUM card, as the assignment asks. |
| P1-6 | Waterfall "New money vs market change" (Net Flows → Market Change → Total) | Plotly `go.Waterfall` | Same |
| P1-7 | Clustered bar by region (Net Flows vs Market Change), sorted by AUM change | Plotly horizontal bar, sorted by AUM change, starting from zero | Same |
| P1-8 | Clustered bar by client tier (Net Flows vs Market Change) | Plotly horizontal bar, sorted, starting from zero | Same |
| — | (none) | **AUM trend:** Plotly line of monthly Ending AUM, selected year vs prior year | **ADD:** required by HW8; in Power BI this view existed only on page 2 |
| — | (none) | Caption listing the active filters | **ADD** (all pages) |

### Report page 2, "Segment Detail" → app page **Advisor Explorer** (drill-down section)

In Power BI, page 2 was a drill-through for one client tier. In Streamlit, the sidebar **Client tier** filter does the tier selection. The advisor `selectbox` starts on **"All advisors (firm)"**. With Tier = HNW and Year = 2024, the drill-down section therefore shows exactly what page 2 shows, which is how I reconcile it. Picking a single advisor then goes one level deeper than Power BI could.

| # | Power BI visual | Streamlit element | Status |
|---|---|---|---|
| P2-0 | Drill-through page with a back button | Section on the Advisor Explorer page, driven by `st.selectbox("Advisor")` | **CHANGE:** Streamlit has no drill-through. A selectbox is simpler, and the shared sidebar keeps the filters. |
| P2-1…5 | Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha + Alpha Signal, Net Flows, Market Change | `st.metric` row | Same |
| P2-6 | Line: AUM by month, this year vs LY | Plotly line: accent color for this year, gray dashed for LY | Same |
| P2-7 | Table: top 10 clients by Ending AUM, with region and AUM YoY % | `st.dataframe` with `st.column_config` (currency, percent, progress bar for AUM) | Same |
| — | (none) | **Advisor scorecard** table for all advisors: Ending AUM, clients, fee rate, gap vs firm (bps), flag | **ADD** |

### New page: **Client Explorer** (no Power BI equivalent)

| Element | Streamlit | Status |
|---|---|---|
| Page filters: risk profile, AUM range, "exclude suspect returns" | `st.pills`, `st.slider`, `st.toggle` (page-specific) | **ADD** |
| Client list | `st.dataframe` + `st.column_config` | **ADD** |
| Download | `st.download_button` (CSV of the filtered list) | **ADD** |
| One-client detail | `st.selectbox` → return YTD vs benchmark YTD by month (Plotly line) + KPI cards | **ADD** |

### New page: **About**

KPI definitions, data limitations, and the AI-assisted, audited summary with its audit table. **ADD**

### Look and layout (CHANGE from Power BI)
- **Theme:** a very pale blue page with every KPI and chart on a white card, and one accent blue (#118DFF, the same as the Power BI report). Grey is for context (last year, market change).
- **Filters as buttons:** a Year slider and clickable pills for tier and region, instead of Power BI drop-down slicers. Quicker to use, and there's nothing to type.
- **Titles:** every insight title sits above its chart as text (one style everywhere), so long titles wrap instead of being cut off.
- **Growth Overview layout:** KPI cards / waterfall + trend / tier + region, side by side. The Power BI page had the tier chart full width.
- **Line charts zoom:** the AUM trend axis does not start at $0, so the yearly climb is visible. Bar charts still start at zero (Week 11).

### Added across the app (beyond Power BI)
- `pytest` tests that check the KPI functions against the Assignment 6 verified values
- Empty-state handling: `st.warning` + `st.stop` when no data matches the filters
- CSV download, and a public URL (no Power BI license needed)

---

## 3. Data plan

### Tables (built in `wildcat/data.py`, cached in `streamlit_app.py`)

| Table | Grain | Built from | Used by |
|---|---|---|---|
| `monthly` | month × client tier × advisor (**4,500 rows**: 60 months × 3 tiers × 25 advisors) | snapshots, fees, transactions + `dim_client` (tier), `dim_advisor` (name, region) | Growth Overview, Advisor Explorer (scorecard + KPI cards + trend) |
| `client_snapshots` | client × month | `fact_portfolio_snapshot` + `dim_client` (name, tier, risk profile) + `dim_advisor` (advisor, region) + `dim_benchmark` (benchmark name) | Advisor Explorer (top 10 clients), Client Explorer |

Columns in `monthly`: month, year, client_tier, advisor_id, advisor, region, ending_aum, clients, fees, fee_basis, net_flows, **alpha_num**, **alpha_den**.
- `alpha_num` = Σ(aum × active_alpha_ytd) and `alpha_den` = Σ aum, both **only for rows with `is_return_suspect = 0`**

### Balances vs flows

| Measure | Type | How it is aggregated across months |
|---|---|---|
| Ending AUM, Ending AUM LY | **Balance** | Last month in the selection only, never summed across months |
| Ending Clients | **Balance** | Last month only |
| AUM-Weighted Alpha | **Balance** (YTD at a point in time) | Last month only: Σ alpha_num ÷ Σ alpha_den |
| Avg AUM per Client | Ratio of two balances | Ending AUM ÷ Ending Clients (same month) |
| Net Flows | **Flow** | Summed (Deposits − Withdrawals only; dividends, buys and sells excluded) |
| Total Fees | **Flow** | Summed |
| Market Change | Derived | (Ending AUM − Ending AUM LY) − Net Flows |
| Effective Fee Rate (bps) | Rate | Recomputed from sums: Σ fees × 12 × 10,000 ÷ Σ fee_basis |
| Fee Yield (bps) | Rate | Recomputed from sums: Σ fees × 12 × 10,000 ÷ Σ monthly AUM |
| AUM YoY %, Organic Growth Rate | Rate | From the values above; NaN (no prior year) in 2020 |

Rates are never averaged across rows. The first year in the data (2020) shows "n/a" for every prior-year measure, not 0.

**Alpha Signal thresholds** (same as Assignment 7): **Outperforming** if weighted alpha ≥ +2.0%, **Lagging** if ≤ −2.0%, otherwise **In line**.

**Advisor flag:** gap vs firm = advisor's effective fee rate − firm's effective fee rate (bps, same filters). Flag "Below firm" if the gap ≤ −3 bps, "Above firm" if ≥ +3 bps, otherwise "In line". (I tested 5 bps first, but it flagged only 1 of 25 advisors in 2024; 3 bps flags 6.)

---

## 4. Shared state

| Filter | Where | Widget | `key=` | Applies to |
|---|---|---|---|---|
| Year | Sidebar (all pages) | `st.select_slider`, default = latest year (2024) | `"year"` | Every page |
| Client tier | Sidebar (all pages) | `st.pills` (multi), default = all tiers on | `"tiers"` | Every page |
| Region | Sidebar (all pages) | `st.pills` (multi), default = all regions on | `"regions"` | Every page |
| Advisor | Advisor Explorer only | `st.selectbox`, default = "All advisors (firm)" | `"advisor"` | Advisor Explorer drill-down |
| Risk profile | Client Explorer only | `st.pills` (multi), default = all on | `"risk"` | Client Explorer |
| AUM range | Client Explorer only | `st.slider` ($M) | `"aum_range"` | Client Explorer |
| Exclude suspect returns | Client Explorer only | `st.toggle`, default = on | `"exclude_suspect"` | Client Explorer |
| Client | Client Explorer only | `st.selectbox` | `"client"` | Client Explorer detail |

The shared filters are created once in `streamlit_app.py`, before `st.navigation(...).run()`. Because they have a `key=`, `st.session_state` keeps the values when you switch pages. Every page reads them from `st.session_state` and shows them in a caption, e.g. *"Year: 2024 · Tiers: All · Regions: All · compared with 2023"*.

**Empty states:** if the filters leave no rows (e.g. no tier selected), the page shows `st.warning("No data for these filters…")` and calls `st.stop()`. It never shows a traceback or an empty chart.
