# AI use log: HW8

Tools: **Claude** (chat, with access to my repo folder) to draft code and text; **Claude Code** in VS Code to review the finished `hw08/` folder (Part F.2, see README). I ran every step myself in VS Code and the terminal, following ICE 13: **describe → run → check → understand → save**.

---

## Prompt 1: Plan and spec from my Power BI report (Part A)

**Prompt (summary):** I shared the HW8 assignment and asked to work through it step by step, building on ICE 13. Claude read my Assignment 7 Power BI screenshots (`hw07/dashboard/page1.png`, `page2.png`), my HW7 reconciliation file and my ICE 13 code, and drafted `spec.md`.

**What I used:** the page-by-page map of every Power BI visual to a Streamlit element (marked Same / ADD / CHANGE), the balances-vs-flows table, and the shared-filter plan.

**What I changed:**
- Checked that the HW7 Alpha Signal thresholds (±2%) were copied over correctly.
- The advisor flag was first set at ±5 bps. When we checked the data, it flagged only 1 of 25 advisors, so I changed it to ±3 bps (6 advisors).
- Kept the decision to move the Risk Profile slicer to the Client Explorer, and wrote down why (the firm table has no risk-profile column).

## Prompt 2: Data layer and metrics module (Part B)

**Prompt (summary):** Split my ICE 13 `wildcat_data.py` into `wildcat/data.py` and `wildcat/metrics.py`. Add `dim_benchmark`, the alpha columns (suspect returns excluded), `client_snapshots()`, `growth_split`, `weighted_alpha`, and a `money()` that handles negatives and NaN. Then: *"I don't want the python file for streamlit to be the exact same wording as ICE13. Make sure there are some differences."*

**What I used:** both modules. I ran `python -c "... print(len(m), money(ending_aum(...)))"` and got `4500 $12.73B`, which matched my HW7 value.

**What I changed:** asked for the docstrings, comments and variable names to be rewritten so the code isn't a copy of ICE 13.

**Error Claude made, caught by checks:** when Claude rewrote `data.py` in new wording, it renamed `snapshot_date` to `month`. But the snapshot CSV **already has a `month` column** (the month number, 1–12), so the table ended up with two `month` columns and the app crashed when the pages ran. Claude's test run of every page caught the crash before I ran anything. The fix drops the old integer `month` column first (`data.py`, step 1). After the fix, the 4,500 rows and $12.73B matched again.

## Prompt 3: Pages, then a redesign (Part C)

**Prompt (summary):** Build the four pages from the spec (Growth Overview rebuilding my Power BI *Growth Drivers* page from its screenshot, plus Advisor Explorer, Client Explorer and About). After running it, I asked: *"I don't like the blue background… I want the Filters on the side to be clickable buttons… Make it more aesthetic looking."* Then: a pale blue background with white cards, Year as a slider, and pills for tier and region. Later I also asked for green and red change badges on every card, and a cleaner Client Explorer headline.

**What I used:** all four pages, the card layout, the slider and pills, and the badges.

**What I changed:**
- The design: I chose the background, the slider and the badges myself.
- Asked for a shorter Advisor Explorer headline.
- Asked to show AUM as $82.4M (not cents) and to drop the Tier column so the client table fits.
- Asked to remove the misleading up-arrow on the "62% of clients" badge.
- Asked for 🔺/🔻 markers on the advisor flags.

**Errors caught by checks:**
- In 2022 (when AUM fell), the tier chart title said *"net flows were −11% of total growth"*, which makes no sense when AUM shrank. Running every page for every year caught it, and the title now handles a falling year.
- The 2020 advisor chart said *"vs 2019"*, a year that isn't in the data.
- Titles with two dollar amounts (e.g. *"-$777.7M vs net flows $75.6M"*) would have rendered as a math formula, because Streamlit reads `$…$` as LaTeX. Every title now escapes `$`.

## Prompt 4: Tests (Part D)

**Prompt (summary):** Write `tests/test_metrics.py` with at least five pytest tests that call the metrics module and assert my verified Assignment 6/7 values, including a trap test and a first-year test.

**What I used:** 10 tests. Every expected value comes from my HW6/HW7 reconciliation files or the ICE 13 Checkpoint 2b output, not from the app. I ran `pytest -q` and got `10 passed`.

**What I changed / checked:** asked for the source of each expected value to be written in the test file, and confirmed the tests really can fail. Breaking the code on purpose (summing AUM across months, including suspect returns, returning 0 for 2020) made the right tests fail.

**Problem caught before deployment:** my repo's root `.gitignore` has `*.csv`, so the six data files were **never pushed to GitHub**. The deployed app would have crashed with `FileNotFoundError`. Fixed by adding `!hw08/data/wildcat/*.csv`; I checked `git status` listed all six CSVs before committing.

## Prompt 5: Audited summary for the managing director (Part F.3)

**Prompt (summary):** Using only my verified 2024 numbers (from the tests and reconciliation files), write a 120–150-word summary for the managing director.

**What I used:** the draft in `content/ai_summary.md`, shown on the About page under an "AI-assisted and audited" label, with an audit table tracing every number to its metric function and test or reconciliation row.

**What I changed:** Reworded a few phrases ('showing a gain of', 'added only') and checked that the word count and every number still matched the audit table.

**How I audited it:** every number was recomputed with the metric functions before it went into the text (e.g. Northeast AUM change = $32.2M flows + $703.1M market = $735.3M; 2023 organic growth 0.83% from the A6 file).
