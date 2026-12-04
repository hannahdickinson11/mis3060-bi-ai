"""About: KPI definitions, data limitations, and the AI-assisted, audited summary.

The summary text is static (content/ai_summary.md); the app makes no live AI calls.
"""

from pathlib import Path

import streamlit as st

from app_shared import card, filter_caption
from wildcat.metrics import ALPHA_LAG, ALPHA_OUTPERFORM, FEE_GAP_FLAG_BPS

CONTENT = Path(__file__).resolve().parent.parent / "content"

st.title("About this app", anchor=False)
filter_caption("definitions below apply to every page")

st.markdown("""
**Wildcat Capital Insights** rebuilds my Assignment 7 Power BI report as a Streamlit app.
Every number comes from the functions in `wildcat/metrics.py`. Those functions are tested with
`pytest` against my Assignment 6 verified values (see `tests/test_metrics.py`).
""")

with card("definitions"):
    st.markdown(f"""#### KPI definitions

| KPI | Definition | Type |
|---|---|---|
| Ending AUM | AUM in the **last month** of the selection, summed across clients in that month | Balance |
| Ending AUM LY | Ending AUM for the year before | Balance |
| AUM YoY % | (Ending AUM − Ending AUM LY) ÷ Ending AUM LY | Rate |
| Net Flows | Deposits − Withdrawals, summed (dividends, buys and sells excluded) | Flow |
| Market Change | (Ending AUM − Ending AUM LY) − Net Flows | Derived |
| Organic Growth Rate | Net Flows ÷ Ending AUM LY | Rate |
| Total Fees | Fee dollars, summed | Flow |
| Effective Fee Rate | Σ fees × 12 × 10,000 ÷ Σ fee basis (bps) | Rate from sums |
| Fee Yield | Σ fees × 12 × 10,000 ÷ Σ monthly AUM (bps) | Rate from sums |
| Ending Clients | Clients in the last month | Balance |
| Avg AUM per Client | Ending AUM ÷ Ending Clients | Ratio |
| AUM-Weighted Alpha | Σ(AUM × active alpha YTD) ÷ Σ AUM, last month, suspect returns excluded | Balance |
| Alpha Signal | Outperforming ≥ {ALPHA_OUTPERFORM:+.0%}, Lagging ≤ {ALPHA_LAG:+.0%}, otherwise In line | Label |
| Advisor flag | Advisor fee rate − firm fee rate; flagged at ±{FEE_GAP_FLAG_BPS:.0f} bps | Label |

Rates are always recomputed from sums, never averaged. The first year (2020) has no prior year,
so its prior-year measures show **n/a**, not 0.
""")

with card("limits"):
    st.markdown("""#### Data limitations

- **Synthetic data.** Wildcat Capital is a fictional firm built for MIS3060. Don't use these numbers for real decisions.
- **Market Change is not market return.** It is whatever AUM change net flows don't explain, so it includes investment performance, fees and other cash effects.
- **Suspect returns.** 3,875 snapshot rows (about 3%) are flagged `is_return_suspect = 1`. They are left out of AUM-Weighted Alpha. The Client Explorer can hide those clients too.
- **Monthly snapshots.** AUM is a month-start snapshot, so "Ending AUM" for a year is the December snapshot.
- **2020 is the first year**, so it has no growth split.
- **Clients who leave mid-year** (162 client-years) have no December AUM, so the Client Explorer leaves them out of that year's list, along with their returns. Their earlier months still count in the firm-level monthly totals.
""")

summary_file = CONTENT / "ai_summary.md"
with card("summary"):
    st.markdown("#### Summary for the managing director")
    if summary_file.exists():
        st.caption(":material/smart_toy: **AI-assisted and audited.** Drafted with Claude from my "
                   "verified 2024 numbers, then edited by me. Every number is traced in the audit "
                   "table below.")
        st.markdown(summary_file.read_text(encoding="utf-8"))
    else:
        st.info("The audited summary will be added in Part F.")
