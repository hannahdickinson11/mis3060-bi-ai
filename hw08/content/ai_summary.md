 >In 2024, Wildcat Capital's assets under management rose 19.6% to \$12.73B, showing a gain of \$2.08B. Almost all of that growth came from the market: market change added \$2.01B (96%), while net new money from clients added only \$77.5M (4%). Organic growth was 0.73% of last year's AUM, slightly below 2023's 0.83%. UHNW clients drove most of the market gain (\$1.57B), and the Northeast added the most AUM of any region (\$735.3M). The firm earned \$48.7M in fees at an effective rate of 45.5 bps. AUM-weighted alpha was +1.45%, an "In line" signal. Six of our 25 advisors charge at least 3 bps above or below the firm's rate and are worth a pricing review. Because growth depended on markets, raising net new money should be the 2025 priority.

*129 words · Year 2024, all tiers, all regions*

#### Audit table

| Number in the summary | Metric function (`wildcat/metrics.py`) | Test or reconciliation row |
|---|---|---|
| \$12.73B Ending AUM | `ending_aum` | `test_firm_2024_kpis`; README reconciliation row 1 |
| +19.6% YoY | `growth_split(...)["aum_yoy_pct"]` | `test_growth_split_2024` (A6: 0.19583) |
| \$2.08B AUM change | `growth_split`: `ending_aum − ending_aum_ly` | `test_growth_split_2024` (flows + market = change) |
| \$2.01B Market Change (96%) | `growth_split(...)["market_change"]` | `test_growth_split_2024`; README reconciliation row 2 |
| \$77.5M Net Flows (4%) | `net_flows` | `test_firm_2024_kpis` (A7: 77,513,055.26) |
| 0.73% Organic Growth | `growth_split(...)["organic_growth_rate"]` | `test_growth_split_2024`; README reconciliation row 3 |
| 0.83% Organic Growth 2023 | `growth_split(df, 2023)["organic_growth_rate"]` | A6 `measure_reconciliation.csv`, year=2023 (0.83267%) |
| \$1.57B UHNW Market Change | `growth_split` on Tier = UHNW | A7 `kpi_reconciliation.csv`, tier=UHNW (1,572,474,887.34) |
| \$735.3M Northeast AUM change | `growth_split` on Region = Northeast | `test_northeast_region_2024` (\$32.2M flows + \$703.1M market) |
| \$48.7M Total Fees | `total_fees` | `test_firm_2024_kpis` (ICE 13 Checkpoint 2b) |
| 45.5 bps Effective Fee Rate | `effective_fee_rate_bps` | `test_firm_2024_kpis` (ICE 13 Checkpoint 2b) |
| +1.45% alpha, "In line" | `weighted_alpha`, `alpha_signal` | `test_weighted_alpha_excludes_suspect_returns` (A6: 0.01448) |
| 6 of 25 advisors flagged | `advisor_scorecard` (±3 bps) | Advisor Explorer headline, 2024 defaults (`screenshots/advisor_explorer.png`) |
