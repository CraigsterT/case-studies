# Income Statement side project: build log and decisions

Purpose: test how portable our 3-way financial statements method is by applying it to a different set of accounts (old demo data, simplified, manipulated). Figures are fictitious. This is also a teaching log: what we did, why, and where we deviated from the main model (`financial-statements`).

Date of this log: 26 Nov 2026.

## 1. The source data (Accounts.xlsx)

| Table | Columns | Notes |
|---|---|---|
| `journal_transactions` | Transaction Date, JournalEntryTransID, JournalEntryID, AccountID, Debit, Credit, Transaction Date2 | 354,541 lines, 92,536 entries, 230 accounts, 1 Jan 2020 to 16 Oct 2025 |
| `sage_category` | CHART, CATEGORY, FLAG_ASSET_LIABILITY, NAME, LOW, HIGH, SORT_ORDER | Account ranges per report line. Same idea as CATEGORY in the main model |
| `sage_goup` (sic) | CHART, CATEGORY, TITLE | Group titles. Same idea as CAT_TITLE |

### How it differs from the main model's data

| Main model | This data | What we did |
|---|---|---|
| Signed `AMOUNT` | `Debit` and `Credit` | Added `Amount = Credit - Debit` (revenue positive, costs negative, so subtotals just add) |
| `ACCOUNT_REF` text, nominal ledger with names | Numeric `AccountID`, no names | `Accounts` built from the IDs in the journals; label is "Account <ID>" |
| `DETAILS = "Ledger Year End"` identifies year-end journals | No DETAILS column | Flag by size and date (section 3) |
| Balance sheet and P&L | P&L only (CHART 1, asset/liability flag always 0) | One statement only: no balance sheet, cash flow or debtors possible from this data |
| Budget exists | No budget | To be created later |
| Subtotals built as custom lines | Subtotals are already ranges in `sage_category` | No subtotal logic needed (see section 2) |
| Date column `DATE` | `Transaction Date` plus an identical duplicate `Transaction Date2` | Duplicate hidden; to be removed in Power Query |

### Data findings (all checked by query)
- Every one of the 230 AccountIDs falls inside at least one LOW/HIGH range (nothing unclassified).
- Debits exceed credits by 88.43 overall. It sits in one ordinary entry, not in the year start entries.
- 31,521 lines have both a debit and a credit, nearly always unequal, so each line is a net of two amounts. Credit minus Debit is the right measure.
- 12,720 lines are zero on both sides (harmless).
- Tax equals 100% of profit before tax in FY2020 to FY2023, so Profit After Tax is exactly zero. FY2024 is -8,662 and FY2025 is +8,750. Demo data artefact.
- Journals effectively stop in Feb 2025 (Mar 2025 has 270 lines, Oct 2025 has 14), so FY2025 is a stub.

- **Tax is a plug (found 26 Nov, 15:05).** In almost every month the Tax line is exactly the opposite of Profit Before Tax, so Profit After Tax is zero. Only eight months differ: Jan 2022 -1,092; Apr and May 2022 +364 each; Jun 2022 -5,580; Jul 2022 +5,944; Sep 2024 +88; Nov 2024 -8,750; Jan 2025 +8,750. Profit Before Tax itself is only hundreds or low thousands in most months against roughly 1.7 million of monthly revenue (108.6 million over about 62 months; an earlier version of this note wrongly said 9 million). This is manufactured demo data, not a fault in the model or the year start journals (those are dated 1 January and only affect January). Lesson: check the data's own patterns (for example profit by month) before assuming a modelling fault; a zero line can be the source.
- Include with the Year start switch reverses revenue and costs in January (EBITDA goes negative) but nets to zero at Profit After Tax, so the bottom line does not move.

## 2. Chart of accounts design

`sage_category` has one row per range. The names repeat per range, so a name can have several ranges (e.g. "Sales - Draft Products" has four).

Categories fall into two types:
- Detail categories with several names (Revenue, Cost of Goods Sold, Operating Expenses, Depreciation & Amortization).
- Single-name categories whose name equals the group title (Gross Profits, EBITDA, Profit Before Interest & Tax, Profit Before Tax, Profit After Tax, Interest, Tax). Their LOW/HIGH ranges are cumulative: they list every account that belongs in that subtotal.

Check of the subtotal ranges (account counts): Revenue 86, COGS 29, Gross Profit 115 (= 86 + 29), Operating Expenses 111, EBITDA 226 (= 115 + 111), D&A 2, PBIT 228, Interest 1, PBT 229, Tax 1, PAT 230 (= every account). EBITDA excludes depreciation, amortisation, interest and tax, as it should.

Lesson: because the subtotals are already account ranges, they come out of the bridge like any other line. No subtotal DAX is needed. This is the main portability point versus our main model.

### Tables
- `ChartOfAccounts` (calculated): 51 lines. Columns LineID, CategoryID, Line, Kind (Group/Detail), LineOrder, Group, Level.
  - Group lines: LineID `1-<category>`, order `category * 100 + 99`.
  - Detail lines: LineID `1-<category>-<sort order>`, order `category * 100 + sort order`. Details sort above their group total.
  - `Line` sorts by `LineOrder`, `Group` by `CategoryID`, `Kind` by `Level`.
  - The "Sales - " and "COGS - " prefixes are stripped from detail names because the Group now carries that meaning.
  - After stripping, 12 names exist under both Revenue and Cost of Goods Sold (Draft, Specialty, Non-Alcoholic, Bottled, Packaged, Local, Bulk, Third Party, Private Label, Seasonal, Imported and Canned Products). A matrix merges rows with identical text, so these are made unique (see "Duplicate names" below).
- `Accounts` (calculated): one row per AccountID in the journals.
- `BridgeAccounts` (calculated): one row per (LineID, AccountID) built from the LOW/HIGH ranges, at group level and detail level.
- Relationships: Journals to Accounts (many to one), BridgeAccounts to Accounts (many to one, both directions), BridgeAccounts to ChartOfAccounts (many to one), Journals to Dates.
- `sage_category` and `sage_goup` stay in the model because the calculated tables read from them. They are hidden. The auto-detected relationship between them was deleted (it filtered nothing and nothing used it). In the main model the equivalents are staging queries that are not loaded. Moving the chart of accounts into Power Query would let us disable load here too.

### Duplicate names (the invisible character technique)

Problem: a matrix (and any visual) merges rows whose text is identical, even when they are different report lines. Stripping the "Sales - " and "COGS - " prefixes made 12 detail names appear twice, once under Revenue and once under Cost of Goods Sold, so a visual with Line alone would add revenue and cost together on one row.

Fix, as in the main model: append an invisible zero-width space (`UNICHAR(8203)`) to the repeated name. The names look identical on screen but are different strings, so nothing merges. The main model also does this for duplicate account names and category names (`Accounts_duplicateNames`, `Categories_duplicateNames`) and for the spacer rows in the matrix (one, two, three spaces).

How the main model finds duplicates (Power Query): lower-case copy of the name, group by it and count, keep names with a count above 1, then merge (self join) back to the full list to get every row behind each duplicated name, sort so the row to pad is the one to keep, and append the space to the others. Lower-casing means names that differ only by capitalisation also count as the same.

How it is done here (DAX, in the `ChartOfAccounts` expression): the same idea without a separate query. For each detail line, count the lines with the same name in an earlier category (`CategoryID` lower) using a filter over the same table (the DAX equivalent of the self join), and append that many zero-width spaces. The first group keeps the clean name, the next gets one invisible space, a third would get two. Only detail lines are padded; group titles are left alone.

Result: 51 lines and 51 distinct names. Twelve Cost of Goods Sold lines carry one invisible space each. Totals are unchanged. Exact-text matching is used here; if capitalisation differences ever appear, compare on `LOWER` as the main model does.

Gotcha: because the character is invisible, a name that looks the same can fail an equality test, and `LEN` will show one extra character. Use `LEN` or `UNICODE(RIGHT(name,1))` to check.

Alternatives considered: show Group above Line only (works in a matrix, but fails in any visual that has Line alone), or keep the prefixes (clearest and zero risk, but you asked for them removed because the group already says it).

## 3. Year start journals (the 1 January entries)

Finding: each 1 January from 2020 to 2024 has one very large journal entry (about 100 lines, 24m to 44m of debits). All other entries on that date are small and normal.
- IDs: 117045 (2020), 127838 (2021), 151710 (2022), 172481 (2023), 190666 (2024).
- Each nets to zero. The amounts in each reverse the previous year's P&L (e.g. the 1 Jan 2021 entry removes exactly 589,264 of EBITDA, which is all of FY2020's EBITDA). The 2024 entry is smaller and does not tie exactly to 2023.
- So these are year-end closing journals posted on the first day of the next year. This is the same job `DETAILS = "Ledger Year End"` does in the main model.

Why not flag by date alone: 1 Jan also holds ordinary postings, and 1 Jan 2025 has only small ones. Flagging every 1 Jan line would remove real transactions.

Implementation:
- `journal_transactions[EntryDebit]` (calculated column): total debit of the whole journal entry.
- `journal_transactions[JournalType]`: "Year start" when the date is 1 January and EntryDebit is at least 1,000,000, otherwise "Normal". Result: exactly 5 entries, 514 lines, net zero.
- `Switch_YearStart`: disconnected table with Exclude and Include.
- `[Year Start Setting]` reads the slicer, default Exclude.
- `[Base_PL_Actual]` sums Amount, and excludes "Year start" lines unless the setting is Include.
- `[Year Start Amount]` shows what the switch removes, line by line.

Why a switch rather than the main model's hard-coded exclusion, and why one table rather than two: the behaviour is visible and reversible, the reconciliation can show both, and every measure reads one source. Candidate to port back to the main model.

## 4. Calendar (Power Query, copied from the main model)

### What happened, in order (and why)
1. **First attempt: DAX calculated table.** Fastest to create and the data range is fixed, but it was a deviation from the main model that I did not flag, and only one date table was built (the main model has two). Craig spotted it.
2. **Second attempt: Power Query queries created through the Power BI Modeling MCP** (parameters, `AnchorDate`, `DatesBase`, `Dates`, `DatesSlicers`). They worked in the model and the file saved, but Desktop did not know about them in its own Power Query editor. A "pending changes in your queries" banner appeared and would not clear. Clicking **Apply changes** wiped all of them (Dates, DatesSlicers, DatesBase and the parameters). A copy of the model from just before that is in `docs\backup-2026-11-26-1245\`.
3. **Final: queries re-created by hand in the Power Query editor**, copied from the main model's "Dates and Periods" group, with the M text kept in `docs\dates-queries-to-paste.txt`. Then Close & Apply, and the relationships, date table marking and sort-by columns were added afterwards through the MCP.

### The final design (identical in shape to the main model)
- Parameters: `YearEndMonth = 12`, `YearsBack = 5`, `YearsForward = 2`.
- `RefreshDate` = today (`Date.From(DateTimeZone.UtcNow())`), `FiscalYear`, `MinDate`, `MaxDate`, `Date_OpeningBalance` (= MinDate - 1 day; `Dates` depends on it, so all 10 queries are needed).
- `Dates` (18 columns including the Relative* and Aged* columns) and `DatesSlicers` (`let Source = Dates in Source`).
- Window: 31 Dec 2019 to 31 Dec 2028. The first row is 31/12/2019 (FiscalYear 2019, Q4) because of `Date_OpeningBalance`.
- **Deviation dropped:** the earlier fixed `AnchorDate` and `DatesBase` staging query are gone. Because the calendar is anchored on today, **YearsBack must rise each year** to keep FY2020 in the window (6 in 2027, and so on). The data is old and fixed, so this is the cost of staying identical to the main model.
- Relationships: `Journals_to_Dates` (journal_transactions[Transaction Date] to Dates[Date], many to one, single, active). `DatesSlicers_to_Dates` (DatesSlicers[Date] to Dates[Date], many to one, single, **inactive**).
- `Dates` marked as the date table. On both date tables: `Month` sorts by `Period`, `MonthYear` by `RelativeMonth`, `Quarter` by `QuarterNo`.
- With a December year end FiscalYear equals the calendar year, so Dates and DatesSlicers look the same for fiscal purposes. Both are built anyway to keep the main model's shape and prove `YearEndMonth` drives everything.

### Lessons (apply to any Power BI project)
- **Power Query queries and tables must be created in Desktop's Power Query editor.** Queries added through the MCP/TOM connection are unknown to Desktop's own query list, trigger the pending-changes banner, and are removed by Apply changes.
- **The MCP is safe for:** DAX calculated tables, columns, measures, relationships, hiding objects, sort-by columns and marking the date table.
- **Banner dialogs:** *Apply changes* rebuilds the model from Desktop's own queries (anything the MCP added to Power Query is lost). *Apply later* on save writes the TMDL as it stands.
- **Connections go stale** after Desktop applies or restarts: list instances, then reconnect (the port changes each launch). Do not pass `connectionName` on Connect.
- **New relationships need a Calculate refresh** (`RefreshWithXMLA`, type Calculate) before DAX can use them.
- **Query editor left open** is a usual cause of save and refresh problems; close it with Close & Apply.
- **Copy and paste between two Power Query windows did not work**, so the M text was pasted into new blank queries by hand.

## 5. Measures

| Measure | Table | Purpose |
|---|---|---|
| `Year Start Setting` | `_Measures` | Reads Switch_YearStart, default Exclude |
| `Base_PL_Actual` | `_Measures` | Signed P&L amount for the line in context |
| `Year Start Amount` | `_Measures` | Amount sitting in the year start journals |
| `PL_Actual` | `_Measures` | **Windowed number**, like the main model. Wraps `Base_PL_Actual`, drops the normal Dates filter (`ALL(Dates)`) and applies `Dates[Date]` between `MinDate` and `MaxDate`. Blank when there is no window. Costs negative. Use for charts |
| `MinDate`, `MaxDate` | `_Measures` | The reporting window, driven by the **DatesSlicers** slicers (FiscalYear, Month) and the Period switch. Month: the selected month. YTD: first day of the selected fiscal year to the end of the selected month. Defaults to Month when no Period is selected. Ported from the main model's Dates Measures, **without the 'Dates on a chart axis' scenarios** (and so without Switch_Aggregation), which are not needed until there is a chart by date |

| `FORMAT_PL_Actual` | `_Measures` | Text for the matrix, ported from the main model (simplified). Takes `PL_Actual`, returns blank on the group's own total line (Kind = Group, via `ISINSCOPE(Line)`) so the matrix drops it, multiplies by `MAX(DisplayMultiplier)` and formats as `#,##0;(#,##0)`. Zero or blank shows nothing, so empty lines drop out in a month with no activity. Text, so it cannot be charted or summed |

`ChartOfAccounts[DisplayMultiplier]` (hidden calculated column): -1 for the cost categories 3 COGS, 7 Operating Expenses, 10 D&A, 13 Interest, 16 Tax; 1 for everything else. **Deviation from the main model:** there the multiplier comes from the account class table; here there is no such table, so it is hard-coded by category ID in the column. The spacer-row and percent branches of the main model's measure are left out because this chart has no spacer rows or percent lines. Subtotals keep their natural sign (Gross Profits, EBITDA, PBIT, PBT and PAT show positive when profitable).

Note: `Measures` is a reserved table name, so the table is `_Measures`.

## 6. Checks run
- Unmapped accounts: 0. Journal rows without a date: 0.
- Sum of all `Amount` was 88.43 (equal to the debit/credit imbalance) before the tax accrual journals were added (section 10). The accrual lines are one-sided, so the all-lines total now differs; use the Original setting of the Tax switch to get the source figures back.
- After the final Power Query calendar was applied (13:45): all 354,541 journal rows match a date; window 31/12/2019 to 31/12/2028; fiscal year results unchanged:
- By fiscal year (year start excluded): FY2020 to FY2023 profit after tax is 0; FY2024 is -8,662; FY2025 is +8,750.
- Group totals equal the sum of their details: Revenue 108,631,090; COGS -79,426,654; Operating Expenses -26,376,382; D&A -1,454,511.

### Design history of PL_Actual and FORMAT_PL_Actual (why they changed)
1. `Base_PL_Actual` alone: the group row and its same-named total line both showed the total (Revenue header 108,631,090 and a Revenue line 108,631,090).
2. First `PL_Actual`: blank on the group header, total on the last line. Problem: a collapsed group is a header-only row with a blank value, and a matrix drops rows where every value is blank, so collapsed groups vanished. It only worked with the matrix fully expanded, and single-line groups showed a blank header then a repeated line.
3. Current `PL_Actual`: total on the group row, blank on the total line beneath (this blanking now lives in FORMAT_PL_Actual, see 4). The matrix drops the blank line, so collapse/expand works and single-line groups are one row. This is how the main model behaves (total on the Group row, blank Category line dropped).
4. **Date window added (26 Nov, 14:55).** The matrix slicers did nothing at first, because `DatesSlicers` relates to `Dates` with an **inactive** relationship, so slicing it filters nothing in the model. In the main model the slicers only feed the `MinDate` and `MaxDate` measures, and the windowed measure applies them. Same here: `PL_Actual` became the windowed number, and the group-total-line blanking moved into `FORMAT_PL_Actual` (presentation), which is the main model's split (Base = no window, PL_Actual = window, FORMAT = display). New table `Switch_Period` (Month / YTD) is the Period slicer.
- Side effect to remember: in a matrix a flat table of Lines (no Group on the rows) loses the Kind = Group lines because `FORMAT_PL_Actual` blanks them. Use `PL_Actual` (number) there.
- Credit-balance cost lines show in brackets after the sign flip (e.g. COGS "Other" (253,886), Travel & Entertainment (78,732)). That is correct: a net credit in a cost account.

## 7. Open items
- Budget and variances (needs a budget table; nothing exists in the source).
- (done 26 Nov) MinDate/MaxDate window measures, Month/YTD switch and the Period slicer on the report page.
- Chart by date (month axis) will need the axis scenarios of MinDate/MaxDate and a Switch_Aggregation table, as in the main model.
- Grand total row under Profit After Tax cannot be switched off in this Desktop build (no toggle in Row grand total); it is masked by font colour and still faintly visible. Options if it matters: make the measure return blank when neither Group nor Line is in scope, or cover it with a shape.
- Consider moving ChartOfAccounts, Accounts and BridgeAccounts into Power Query.
- Debtors and cash flow depend on data this file does not have.
- (done 26 Nov, 16:10) Tax correction built: see section 10.

### Checks on the date window (26 Nov, 14:55, simulated slicers in DAX)
- No slicers: window 31/12/2019 to 31/12/2028, profit after tax 88.43 (all data).
- FY2022 March: window 01/03/2022 to 31/03/2022; PL_Actual equals an independent CALCULATE on Dates for the same month (about 0 profit after tax).
- FY2022 March YTD: window starts 01/01/2022; profit after tax -1,092 from both methods.
- Year Start switch on Revenue: January 2022 Exclude 1,287,893 against Include -17,594,136; FY2022 YTD Exclude 19,670,539 against Include 788,510. The year start journals reverse revenue, which is why Exclude is the default.
- Pitfall: a slicer on a table with an inactive relationship appears to do nothing. It is working as designed; it only drives the measures.

## 8. Matrix formatting recipe (income statement visual)

Settings read from the saved report file (`Income_Statement.Report/definition/pages/.../visual.json`, visual type `pivotTable`), on 26 Nov 2026. Reuse on any statement matrix.

**Fields**
- Rows: `ChartOfAccounts[Group]` then `ChartOfAccounts[Line]`. Values: `_Measures[FORMAT_PL_Actual]` only. No columns yet.
- Visual filters Group, Line and the measure are left at "is (All)".

**Layout and behaviour**
- Row headers: stepped layout, indentation 15. **Auto-expand on** (all groups open down to Line when the visual loads). **+/- expand buttons off**, so groups cannot be collapsed by mistake. Why auto-expand is needed with the older `PL_Actual` is in the design history above; with the current `PL_Actual` the group row has a value, so collapsing would also work.
- Grid text size 19.
- **Blank rows: on** (`blankRows.showBlankRows = true`). This produces the empty line between groups, so no spacer rows are needed in the chart of accounts or Power Query. (UI label not captured in the snips; it is the Blank rows setting of the matrix.)
- Value column: **alignment Right** (set under Specific column > Series = FORMAT_PL_Actual, because a text measure aligns left by default), with the "apply to total" styling on.
- Title off. Style preset None.

**Subtotals** (this is the choice discovered while building)
- Row subtotals: on, column subtotals off, position **Top** (the group row carries the group total, which is our current design). 
- Alternative layout tried in the session: Format > Row subtotals > Rows > Show subtotal on, label "Total", position **Bottom**. That puts a plain "Total" line under each group's details (traditional statement look). It works because the group row and a subtotal row can both be shown. For that layout the group header would normally be blank, which means changing `PL_Actual` so the group row does not carry the total. Not adopted; recorded as an option.

**Grand total row**
- This Desktop build shows no on/off toggle under Row grand total or Column grand total, so the row cannot be removed. It repeats Profit After Tax (88).
- Workaround used: Row grand total > Values > font colour set to a theme colour close to the visual background, with "Apply to labels" on so the word "Total" is also masked. The colour picker's hex for the background read #FFFFFF, which does not match what is on screen (the visual background is transparent over the page colour), so the match is by eye and slightly visible.
- Caveats: the value still exists (shows in "Show as a table" and Export data), and the colour must be re-matched if the background changes.

**Lessons**
- A matrix drops any row where every value is blank. Design the measure so every row that should appear has a value.
- Use the report file (`visual.json`) to document settings exactly; Desktop only writes it on save, so save first.
- Measure description text is part of the model: keep it in step when a measure changes.

## 9. Tidy-up log

### Auto date/time switched off (26 Nov, 15:14)
- **What:** File > Options and settings > Options > **CURRENT FILE** > Data load > Time intelligence > untick **Auto date/time**, click **OK**, then save.
- **Why:** with it on, Power BI builds a hidden calendar table for every date column (we had five `LocalDateTable_...` plus a `DateTableTemplate_...`). We have our own `Dates` and `DatesSlicers`, so they only add clutter and file size.
- **Result in the saved model:** `__PBI_TimeIntelligenceEnabled = 0` in model.tmdl and the hidden tables are gone from the tables folder.
- **Pitfalls:**
  - Two settings exist: Global (default for new files) and Current File. Only Current File changes an existing project.
  - The change only takes effect after **OK**, then a save. A screenshot with the Options window still open means nothing has been applied.
  - After the save, the MCP connection still showed the old tables until reconnected, so check the saved TMDL or reconnect.
- **Marking the date table is a different thing.** Mark as date table tells the engine which table is the calendar for time intelligence functions. Auto date/time creates hidden calendars per date column. In this model `Dates` was marked (by MCP, after the hidden tables already existed) and the hidden tables stayed until the setting was turned off, so treat marking as not a substitute for this setting.

### Transaction Date2 removed (26 Nov, 15:18)
- **What:** Power Query > `journal_transactions` > Choose Columns, untick `Transaction Date2` > Close & Apply > save. It added a new last step, so earlier steps were untouched.
- **Why:** a duplicate of `Transaction Date` that came from the Excel table. Nothing in the model used it; its only job had been to carry an auto date table.
- **Note on method:** Choose Columns lists the columns to keep, so if the source ever gains a new column this step would silently drop it. Right-click > Remove Columns keeps new columns. For this fixed demo data it makes no difference; for a live source prefer Remove Columns.

### Model state after tidy-up (checked after reconnecting, 15:20)
- 11 tables: journal_transactions (9 columns), sage_category and sage_goup (hidden), Accounts, ChartOfAccounts, BridgeAccounts, Switch_YearStart, Switch_Period, _Measures (7 measures), Dates, DatesSlicers. No hidden auto date tables.
- 5 relationships: journals to Accounts, BridgeAccounts to Accounts (both directions), BridgeAccounts to ChartOfAccounts, journals to Dates (active), DatesSlicers to Dates (inactive).
- Tie-outs unchanged: 354,541 journal rows; all-data profit after tax 88.43; FY2024 -8,662; FY2025 +8,750; January 2022 revenue (Exclude) 1,287,893, matching the matrix.
- Open items left: budget and variance; optionally move ChartOfAccounts, Accounts and BridgeAccounts into Power Query; debtors and cash flow not possible with this data.

## 10. Tax correction (26 Nov 2026, 15:30 to 16:10)

### The problem
Category 16 "Tax" is one account, 623, which the chart calls **Taxes & Licenses**. It has 243 small postings spread through 206 ordinary daily journal entries (for example 72.80 inside a 47-line entry). Each month they add up to exactly minus profit before tax, so profit after tax was zero in all but eight months (section 1, Tax is a plug). Appending tax journals alone would have double counted, so the original postings had to be switched off as well.

### Design (option A, the main model's method)
Same pattern as the main model's `tax-accrual-and-payments.md`: a rates table, a monthly profit-before-tax helper, and monthly journals appended into the journals query, with a one-step undo.

| Query | Loaded? | What it does |
|---|---|---|
| `Journals_Source` | no | Untouched copy of the Excel journals. Needed because `Journals_TaxCharge` is appended into `journal_transactions`; if it read `journal_transactions` it would refer to itself (circular). The main model does the same |
| `Tax_Rates` | no | Inline table: 19% from 1 Jan 2020, 25% from 1 Apr 2023 (UK main rate as understood, not accountant-checked) |
| `Tax_Monthly` | no | Profit before tax by month end from the category 15 account ranges in `sage_category`, leaving out the Year start entries (1 January, debits of 1,000,000 or more, same rule as `JournalType`), then rate in force at month end and tax (rate x profit; a loss month gives a credit). Months that round to zero are dropped |
| `Journals_TaxCharge` | no | One journal line per month on the tax account (read from category 16, so 623): debit if tax is positive, credit if it is a credit. New IDs: JournalEntryID 9,000,000 + yyyymm, JournalEntryTransID 90,000,000 + yyyymm (source maximums are 205,110 and 5,565,342) |
| `journal_transactions` | yes | One new last step: `Table.Combine({#"Removed Other Columns", Journals_TaxCharge})`. To undo, delete that step |

The M text is in `docs\tax-queries-to-paste.txt`.

- **Rates apply per month**, not apportioned by days, so FY2023 (rate change on 1 April) comes out at a blended rate. This is the same simplification noted in the main model.
- **One-sided:** each accrual is a single line on the tax account. There is no balance sheet in this project for the liability, so there is no second line. This is a deviation from the main model, which posts Dr 9001 / Cr 2320.
- **Result:** 61 accrual lines, 31/01/2020 to 31/01/2025 (156,937.59 debit, 2,632.95 credit). Journal rows went from 354,541 to 354,602.

### Model changes
- `journal_transactions[TaxLine]` (calculated column): `Original tax` for the source postings on the tax account, `Tax accrual` for entries of 9,000,000 and above, `Other` for everything else. The tax account is read from `sage_category` (chart 1, category 16), not hard-coded.
- `Switch_Tax` (Corrected / Original, default Corrected) and measure `Tax Setting`.
- `Base_PL_Actual` now also excludes `Original tax` when the setting is Corrected, or `Tax accrual` when it is Original.

### Checks (all by fiscal year, Year start excluded)
- **Original** reproduces the earlier results exactly: profit after tax zero in FY2020 to FY2023, FY2024 -8,662, FY2025 +8,750.
- **Corrected**: tax is the rate x profit before tax and profit after tax is positive.

| FY | Profit before tax | Tax (corrected) | Profit after tax (corrected) |
|---|---|---|---|
| 2020 | 175,189 | 33,286 | 141,903 |
| 2021 | 125,037 | 23,757 | 101,280 |
| 2022 | 51,045 | 9,699 | 41,347 |
| 2023 | 174,354 | 39,396 | 134,958 |
| 2024 | 163,539 | 40,885 | 122,654 |
| 2025 (stub) | 29,131 | 7,283 | 21,848 |

- Spot checks: March 2022 profit before tax 960.90, tax 182.57 (19%); March 2023 accrual 2,733.45 (19% of 14,386.57); April 2023 accrual 148.17 (25% of 592.67); FY2024 tax is exactly 25% of profit before tax.
- All journal dates match the calendar; no unmapped accounts.

### Caveats
- **Include (Year start) with Corrected:** the year start entries reverse the prior year's P&L, including the original tax postings. In Corrected those original postings are excluded, so the tax line is not reversed in Include mode. Include is only for seeing what the year start journals do; do not read profit after tax from it.
- **The margin is still thin** (profit before tax about 0.66% of revenue). The correction removes the zero-profit effect but does not make the business look more profitable; that is the source data.
- **Account 623 is really "Taxes & Licenses".** Using it as the tax line is a choice made for this demo.
- **Lessons:** (1) a helper query that feeds an appended query must read a copy of the source, not the query it is appended to; (2) "Enable load" must be switched off for helper queries, otherwise each becomes a table in the model (italic names in the Queries list = not loaded); (3) a flag column plus a switch keeps the original data available, so a correction can be shown with and without.

## 11. Budget and variance (generated from corrected actuals)

**Why:** mirror the main model's budget design (financial-statements/docs/budget.md) on an unfamiliar chart of accounts. There is no real budget in this data, so one is generated from the actuals.

**Method (decided with Craig):** budget = prior-year same-month corrected actuals x (1 + 5%), by P&L account, FY2022 to FY2024 (FY2021 actuals feed FY2022 and so on). Defaults chosen by Claude because the years and growth were not answered; change `Growth`, `FirstBudgetYear`, `LastBudgetYear` in the table expression to alter them.

**Budget_Facts (DAX calculated table, created through the Power BI Modeling MCP):**
- Columns: Version ("Budget"), Date (month end), AccountID, Amount (journal sign, rounded 2dp), OriginalAmount (the prior-year actual before growth).
- Source rows: journal_transactions with JournalType = "Normal" (year start journals out), TaxLine <> "Original tax" (so the corrected tax accrual feeds the budget), AccountID in BridgeAccounts (P&L accounts only).
- Result: 6,027 rows, 31 Jan 2022 to 31 Dec 2024; sum Amount 291,464.19 = OriginalAmount 277,584.81 x 1.05 (check passed).
- Deviation from main model: main uses Power Query/source data and a Group/Category/AccountName denormalisation; here the table is a calculated table and reaches the chart through Accounts and BridgeAccounts. A calculated table is rebuilt on every refresh, so it moves with the actuals.
- Errors on the way: first expression used an expression as a SUMMARIZECOLUMNS grouping column (error "expects a column name"); rebuilt with SUMMARIZE over Dates[CalendarYear] and Dates[Period] and MAX(Dates[Date]) for the month end.

**Relationships added:** Budget_to_Dates (Date to Dates[Date]) and Budget_to_Accounts (AccountID to Accounts[AccountID]), many-to-one, single direction, both active. Needed a Calculate refresh.

**Measures (folder Budget in _Measures):** Base_PL_Budget, PL_Budget (same MinDate/MaxDate window as PL_Actual; the first version put measures directly inside CALCULATE filters and failed, fixed with VARs), PL_Variance (actual minus budget, journal sign, positive favourable, not multiplied by DisplayMultiplier), PL_Variance_pct (divide by ABS budget), PL_HasData (use for slicer/visual filters), FORMAT_PL_Budget, FORMAT_PL_Variance, FORMAT_PL_Variance_pct ("n/m" over 1000%).

**Check:** full-range query by line returns values for every line; group total lines blank as designed.

**Points to know:** budget exists only for FY2022 to FY2024, so compare one fiscal year with Period = YTD; a window outside those years shows actuals only. Because the budget is the prior year grown 5%, variances mostly show real growth versus 5%. Tax budget follows prior-year corrected tax (19% rate year feeding a 2023 budget), so it is not a fresh rate-based figure.

**Still to do:** budget_vs_actual matrix page in the report (Craig builds in Desktop).

### 11.1 budget_vs_actual page (built by Craig, checked from snips, 26 Nov 2026)
- Page "Duplicate of Page 1" (duplicate of Page 1, same matrix and five slicers) with four value fields: FORMAT_PL_Actual, FORMAT_PL_Budget, FORMAT_PL_Variance, FORMAT_PL_Variance_pct. To rename the page to budget_vs_actual and the column headers to Actual / Budget / Variance / Variance %.
- Checks from the screen: FY2022 Jan: PBT variance (2,660) + Tax variance 505 = PAT variance (2,155) ties. FY2024 YTD (Dec): PAT actual 122,654 = FY2024 total in the model; PAT budget 141,706 = FY2023 corrected PAT 134,958 x 1.05 ties.
- Signs: costs show positive in Actual/Budget; variance in journal sign, so positive = favourable on every line (COGS group Jan 2022: 47,190 favourable).
- Behaviours to know: a line with no prior-year activity has no budget (Third Party Products Jan 2022: actual 63,231, budget blank, variance 63,231, % blank). Lines where the prior year was a net credit produce a negative budget (Travel & Entertainment, Miscellaneous Expense), so their variance % is large or n/m. Both come from generating the budget from noisy actuals, not from the measures.

### 11.2 Page and header renames (Craig, saved 4:40 PM, 26 Nov 2026)
- Pages now "income_statement" and "budget_vs_actual". Column headers renamed to Actual / Budget / Variance / Variance %. Report saved.
- Left for the evening session: conditional formatting on the variance column, visual ideas (chart by month needs the MinDate/MaxDate chart-axis scenarios and a Switch_Aggregation port), remove stray model-build-log.bak.md.

## 12. Sankey (Deneb) - model side

**Why:** Craig wants a Sankey income statement with budget, built in Deneb (Vega) by Claude Code. The model supplies a flat, ready-to-draw dataset so the Vega spec only has to stack nodes and draw links. Demo data: ill-behaved flows are dropped and documented, not fixed.

**Sankey_Flows (DAX calculated table, disconnected):** one row per link. Columns: Source, Target, SourceLevel, TargetLevel (left-to-right column, 0 to 6), ValueGroup, ValueLine, Sign. Rows: 10 chain rows (Revenue > COGS / Gross Profits > Operating Expenses / EBITDA > D&A / PBIT > Interest / PBT > Tax / PAT) plus one row per line of Revenue (line > Revenue), COGS (COGS > line), Operating Expenses and D&A (group > line). 44 rows come back for FY2022 YTD.

**Measures (folder Sankey in _Measures):** Sankey_Actual and Sankey_Budget = value of the TARGET node (group total, or the line) from PL_Actual / PL_Budget, multiplied by Sign so costs are positive; Sankey_Variance = Actual - Budget (positive-flow terms, NOT the favourable/adverse sign of PL_Variance). Anything not greater than zero returns blank, so that link disappears. Measures use VARs, not measures inside CALCULATE filters.

**Checks (FY2022 YTD):** chain flows match the group totals (Revenue 19.67m = COGS 14.26m + Gross Profits 5.41m; PBT 51,045 = Tax 9,699 + PAT 41,347 ties to the matrix). Bulk Products revenue (45,127) negative: dropped. Bulk and Specialty COGS lines have no budget (no prior-year activity): Actual shows, Budget/Variance blank.

**Learning points / caveats:** (1) a node can be larger than the links feeding it because dropped negative lines are missing, so Deneb should size a node as the larger of its in and out totals; (2) COGS line names carry a zero-width space (U+200B) so they differ from the Revenue lines of the same name; strip it for display; (3) use YTD and full years only: a month can have negative PBT; (4) Sankey_Flows is disconnected and unaffected by the Tax/Year start slicers except through PL_Actual itself.

**Claude Code prompt:** docs/sankey-deneb-prompt.md.

## 13. Sankey (Deneb) - report page (Claude Code, 27 Nov 2026)

**What:** new report page **sankey** with a Deneb visual (Vega, not Vega-Lite) that draws the FY income statement as a Sankey, actual with budget comparison, plus five slicers and the "Bristol Traders" title. Brief: docs/sankey-deneb-prompt.md. Style reference: docs/sankey-reference.png (layout and colour only). Semantic model not changed.

### 13.1 Before starting
- **Model check (first attempt, about 18:40):** the TMDL on disk had no Sankey_Flows table and no Sankey measures (all model files last saved 26 Nov 19:19). The section 12 work had been lost because Desktop closed unsaved. Claude stopped and reported it; Craig rebuilt the work and saved it.
- **Model check (second attempt):** confirmed from the TMDL on disk: `tables/Sankey_Flows.tmdl` (saved 27 Nov 18:53) and Sankey_Actual, Sankey_Budget, Sankey_Variance in `_Measures.tmdl` (folder Sankey).
- **Backup:** report definition copied to docs/backup-2026-11-27-sankey/ before any edit.
- **Tools:** the `pbir` CLI is not installed, so the PBIR JSON was written directly by a Python script (valid JSON, repeatable). The Power BI Modeling MCP asked for its EULA to be accepted. Claude did not accept a licence on Craig's behalf and used DAX Studio's command line (`dscmd`) against the open Desktop model instead (read-only queries). The Deneb visual.json format was copied from a Desktop-saved Deneb visual in the Bristol Maps report (Deneb 2.0.1). Property names were checked against Deneb's capabilities.json on GitHub.

### 13.2 Files added or changed (Income_Statement.Report/definition)
- `pages/sankey/page.json`: display name "sankey", 1920 x 1080, FitToPage, no page filters.
- `pages/sankey/visuals/`: `sankey_deneb`, `sankey_slicer_fiscalyear`, `sankey_slicer_month`, `sankey_slicer_period`, `sankey_slicer_tax`, `sankey_slicer_yearstart`, `sankey_title` (descriptive names instead of random ids).
- `pages/pages.json`: sankey added last in the page order and set as the active page.
- `report.json`: `publicCustomVisuals` now lists `deneb7E15AEF80B9E4D4F8E12924291ECE89A` (Deneb, AppSource). Without this entry the visual renders blank with no error.
- docs/sankey-deneb-spec.json: a readable copy of the Vega spec. The live copy is inside sankey_deneb/visual.json as an escaped string. Edit the spec in Deneb's editor in Desktop, then refresh this copy if you want it kept in step.

### 13.3 Page set-up and slicers
- Slicers on the left, positions and styling cloned from budget_vs_actual: FiscalYear (dropdown, default 2023), Month (dropdown, default Dec), Period (list, default YTD), Tax (list, default Corrected), Year start (list, default Exclude). All are single-select, because MinDate/MaxDate use SELECTEDVALUE. The dropdowns are cloned from the budget page's MonthYear slicer and the lists from its Period slicer. The Tax and Year start headers are renamed from "Option" to "Tax" and "Year start" (display names on the slicer, not in the model).
- **Deviation (agreed with Craig):** the brief said to copy five slicers from budget_vs_actual. That page has only the Period and MonthYear slicers; Tax and Year start are page filters there, and the five slicers live on income_statement. Craig chose all five slicers on the sankey page, styled like budget_vs_actual, using FiscalYear + Month (not MonthYear). The budget page's MonthYear slicer carries a visual filter (FORMAT_PL_Budget is not blank) that limits it to budget months; it was not copied.
- The Deneb visual takes the matrix's position on budget_vs_actual (x 139, y 94, 1756 x 986), with the title off, the theme background (#292929) and alt text set.

### 13.4 How the Vega spec works
- **Dataset:** Source, Target, SourceLevel, TargetLevel (columns, not summarised), Sankey_Actual, Sankey_Budget, Sankey_Variance. Links with a blank or non-positive Actual are filtered out in the spec.
- **Nodes:** one per unique Source/Target name. The key keeps U+200B, so COGS lines stay separate from revenue lines of the same name; the label strips it. Totals in and out per node come from aggregate transforms.
- **Size and scale:** node height = max(total in, total out) on one common scale (k = the smallest value of (plot height - gaps) / column total across all columns), with a 10 px gap. Columns = levels 0 to 6.
- **Order within a column:** profit spine first, then costs, then value descending (see deviations). Columns are top-aligned.
- **Links:** cubic Bezier bands, stacked within each node so they do not overlap (outflows ordered by the target's position, inflows by the source's). Each band takes the target node's colour at 35% opacity (stroke 50%).
- **Colour (SoftDark theme semantic colours):** green #5BD667 for revenue lines, Revenue, Gross Profits, EBITDA, PBIT, PBT and PAT; red #FF6B76 for COGS, Operating Expenses, D&A, Interest, Tax and their lines. Text is #F0F0F0 / #B8B8B8, and labels sit on a translucent #292929 box so they read over the bands.
- **Labels:** name, actual (1.2m / 345k / 4.0k) and "▲ +4.6% vs budget" (Variance / Budget; that line is left out when Budget is blank). Level 0 labels sit left of their nodes, all others to the right. Labels are moved apart within each column so they do not overlap (two window passes, down then up), with a short leader line to the node when a label has moved.
- **Tooltips (Power BI tooltip):** links show Flow (Source > Target), Actual, Budget, Variance and Variance % in full numbers with thousands separators. Nodes show the same for the node.
- **Hover:** hovering a node, label or link highlights its path and fades the rest. The path is the node, every ancestor along the single-parent chain, every descendant, and the direct neighbours. Hovering a link highlights the path of its target (or of its source, for revenue-line links).
- **Unallocated stub (learning point):** where a node's in and out totals differ, a short grey dashed stub on the short side shows the difference (minimum 4 px so it can be seen), with a tooltip explaining why.

### 13.5 Deviations from the brief (and why)
1. **The node label value is not max(in, out).** The data showed the opposite of what the brief expected: dropped negative lines make the line side long, not the inflow side short. FY2023 YTD: Revenue inflows (revenue lines) 24,328,491 vs outflows (COGS + Gross Profits) 24,291,463, a difference of 37,028 (Other Revenue is negative, so its link is dropped). Operating Expenses inflow 5,586,559 vs outflows (lines) 5,632,586, a difference of 46,027 (Travel & Entertainment is a net credit). Labelling with max would show Revenue as 24.33m and Operating Expenses as 5.63m, which would not match the matrix. So node **height** = max(in, out) as briefed, so every link fits. The node **label and tooltip value** = the true total: the node's single inflow when it has one, otherwise its outflows (Revenue and the level 0 lines). The difference is the grey stub. A node's budget uses the same rule.
2. **The sort order is not value descending alone.** Sorting by value alone put Operating Expenses and EBITDA among the 13 COGS lines in column 3, and large bands crossed the chart. The order is now: children of green (profit) parents first, then green nodes before red, then value descending. EBITDA > PBIT > PBT > PAT now run along the top edge, as in the reference image, with costs underneath and few crossings.
3. **Rows with a blank Actual do come back** when Budget is not blank (Other Revenue and Travel & Entertainment for FY2023 YTD), so the brief's "rows with blank Actual are not returned" is not quite true. The spec filters them out (Actual > 0).
4. **The variance sign on the labels** follows the brief (Variance / Budget, positive = flow bigger than budget). For cost nodes this is the opposite of the matrix's Variance column, where positive = favourable. COGS shows "▲ +20.8% vs budget" (cost above budget, adverse), while the matrix shows a COGS variance of (3,107,234). A possible next step is to colour the triangle by favourable or adverse.
5. Slicers: see 13.3.

### 13.6 Checks (FY2023, Month Dec, YTD, Tax Corrected, Year start Exclude)
- **The chain balances exactly (from Sankey_Flows):** Revenue 24,291,462.86 = COGS 18,077,405.50 + Gross Profits 6,214,057.36; Gross Profits = Operating Expenses 5,586,558.82 + EBITDA 627,498.54; EBITDA = D&A 287,064.73 + PBIT 340,433.81; PBIT = Interest 166,080.31 + PBT 174,353.51; PBT = Tax 39,395.53 + PAT 134,957.98. All differences are 0.00.
- **Against the matrix measures** (PL_Actual / PL_Budget x DisplayMultiplier by Group, same slicer state): all 11 group totals equal the Sankey node values, for both actual and budget. Revenue actual 24,291,463 / budget 20,654,066 (+17.6%); COGS 18,077,405 / 14,970,172; Gross Profits 6,214,057 / 5,683,895; Operating Expenses 5,586,559 / 5,254,516; EBITDA 627,499 / 429,379; D&A 287,065 / 284,685; PBIT 340,434 / 144,694; Interest 166,080 / 91,096; PBT 174,354 / 53,598; Tax 39,396 / 10,184; PAT 134,958 / 43,414 (= the FY2023 corrected PAT in section 11.1).
- **Rendering:** the spec was first tested offline (Vega 6 in Node, real FY2023 data, hover states rendered), then in Desktop. The page opens on sankey, all seven fields are bound, the slicer defaults are applied, and the labels and values are as above. Screenshots: docs/sankey-screenshot-focus.png (visual in focus mode, 100%) and docs/sankey-screenshot-page.png (whole page).

### 13.7 Learning points / caveats
- **Thin margins on a common scale:** PAT is 0.56% of revenue, so the right-hand columns are only a few pixels tall (the PAT band is about 4 px) while Revenue fills the height. That is the honest picture; the labels carry the numbers. A second view scaled from Gross Profits would show the cost structure below GP more clearly.
- Nodes with a blank budget (Bulk and Specialty revenue, Local Products COGS, Miscellaneous Expense) show actual only. The very large % variances (Specialty COGS +1,843%, Other COGS +944%) come from the generated budget (section 11), not from the visual.
- Claude opened and closed Desktop only to query and take screenshots; nothing was saved from Desktop. When Craig next saves in Desktop, Deneb may add its own properties (for example `vega.version`) to sankey_deneb/visual.json; that is expected.
- Month view: the brief limits the Sankey to full years or YTD. With Period = Month, a node can go negative and drop out, so the chain will not balance.

### 13.8 Working notes: usage and the unsaved-model slip (27 Nov 2026, added by Claude)
- **Unsaved model slip:** the Sankey table and measures were created through the Power BI Modeling MCP in a live Desktop session. Desktop was then closed without saving, so they were lost and had to be rebuilt (from the definitions in section 12) and saved. Rule from now on: after any MCP change to the model, save in Desktop (Ctrl+S, check the title bar time) before closing or handing over to another tool.
- **Why the saved model matters for Claude Code:** Claude Code reads the model from the TMDL on disk, not from the open Desktop session. It checked the TMDL first and stopped when the objects were missing, which is the behaviour we want.
- **Usage cost of the Deneb build:** the Claude Code run was long (many tool calls, an offline Vega test, repeated Desktop open/close for screenshots) and used a noticeable share of the Pro allowance. Anthropic's support article says Pro has a five-hour session limit and a weekly limit, shared across Claude on the web/desktop/mobile and Claude Code, with warnings as you approach them. Check remaining allowance with /status in Claude Code. If the limit is hit, wait for the reset or enable extra usage credits (billed separately); decline the API credit option if you do not want to pay. The article does not say how model choice or session length affects consumption, so that is not claimed here.
- **Practical habits:** keep briefs precise (this one was), do the model work in the chat session and hand Claude Code a saved model, batch visual tweaks into one request, and start a fresh Claude Code session for a new task rather than continuing a long one.
- Source: https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan

## 14. Monthly comparison chart (Deneb, Vega-Lite) - model side

**Why:** Craig's Rayfin app for the original model has a chart showing a metric by month for the selected fiscal year (solid) against the prior year (hatched) with the variance bars above, and a Metric selector (Sales, Gross Profit, Overheads, Total Expenses, Profit after Tax). Same idea here, in a Deneb visual. A matrix with actual, budget and variance for the same year will sit alongside it (Craig builds that).

**Model objects added (through the Power BI Modeling MCP; must be saved in Desktop):**
- `Switch_Metric` (DATATABLE, disconnected): Metric, Sort (hidden); Metric sorted by Sort.
- Measures in _Measures, folder "Monthly chart": `Chart_Metric` (hidden helper), `Chart_Actual`, `Chart_PY`, `Chart_Variance`, `Chart_Direction`.
- `Chart_Metric` = Base_PL_Actual for the group(s) of the chosen metric, costs multiplied by -1 so they read positive. Sales = Revenue; Gross Profit = Gross Profits; Overheads = Operating Expenses; Total Expenses = COGS + Operating Expenses + D&A + Interest + Tax (my definition, Craig can change it; equals Sales minus PAT); Profit after Tax = Profit After Tax.
- `Chart_Actual` / `Chart_PY` = Chart_Metric for the year picked on the DatesSlicers[FiscalYear] slicer (and year - 1), by month on the axis. Deliberately NOT the MinDate/MaxDate window measures (PL_Actual), because those ignore the month axis. They do follow the Tax and Year start switches (through Base_PL_Actual).
- `Chart_Variance` = Actual - PY in chart units (costs positive). `Chart_Direction` = 1, or -1 for the two cost metrics; Variance x Direction gives favourable (positive) / adverse (negative), used for the bar colour.

**Checks (FY2023):** Sales 24,291,463 = Revenue in the matrix; Jan PY (FY2022) 1,287,893 = the January 2022 revenue on the matrix; Profit after Tax 134,958 = corrected FY2023 PAT; Overheads 5,586,559 = Operating Expenses; Total Expenses 24,156,505 = Sales - PAT. 12 months return for any year; months with no data return blank so the bars drop.

**Spec:** docs/monthly-chart-spec.json (Vega-Lite 5, data name "dataset"). Fields to bind in Deneb: Dates[Month], Chart_Actual, Chart_PY, Chart_Variance, Chart_Direction. Offline test render with made-up data on a dark background was checked first (Vega-Lite 5.21). Differences from the app: hatched prior-year bars replaced by a solid grey fill with a light outline (Vega-Lite has no pattern fill); the axis shows month names for every month (the app showed numbers after September); fixed width/height inside the visual (concat views cannot use container sizing).

### 14.1 KPI cards and budget bridge (model side, 27 Nov 2026)
**Why:** fill the space under the monthly chart (monthly_chart page) with a headline row and a budget view. Both are native Power BI visuals; Craig adds them in Desktop.

**KPI cards (selected Metric and FiscalYear, no month on the axis so they total the year):** Chart_Actual, Chart_PY, Chart_Variance (existing), plus new `Chart_Variance_pct` (= Chart_Variance / ABS(Chart_PY); whole years, so a part-year such as FY2025, which ends in February, is compared with a full prior year) and `Chart_Favourable` (= Chart_Variance x Chart_Direction; positive favourable, negative adverse; for card colour rules).

**Budget bridge (waterfall of PAT variance, actual vs budget):** new disconnected table `Bridge_Steps` (Step, Group hidden, Sort hidden; Step sorted by Sort): Revenue, Cost of goods sold, Operating expenses, Depreciation & amortisation, Interest, Tax. Measure `Bridge_Variance` (folder Budget) = PL_Variance for the step's group, journal sign so every step reads positive = helps profit; BLANK when the group's budget is blank, so years with no budget (budget covers FY2022 to FY2024) show an empty bridge instead of actuals shown as variance. The window comes from the page's FiscalYear slicer only: with no Month/Period slicer, MinDate/MaxDate default to the first and last date of the year, so the bridge covers the whole year.

**Checks:** FY2024 steps: Revenue (995,962), COGS 718,635, Operating expenses 246,620, D&A 18,659, Interest (7,485), Tax 481; sum (19,052) = PAT variance on the matrix. FY2022: (160,480), 275,982, (255,741), 38,969, 21,026, 15,246; sum (64,998) = PAT variance (64,997), rounding. FY2025 returns blank. Card values FY2024 Sales: 24,510,074 vs prior year 24,291,463, +0.9%.

### 14.2 monthly_chart page: state at end of session (27/28 Nov 2026) and to-do
**Page contents now:** matrix (Group > Line, Actual and Budget visible, Variance columns to the right of the visible area), FiscalYear dropdown, Metric dropdown, Deneb monthly comparison chart (section 14), and a native waterfall "Bridge_Variance by Step" (Bridge_Steps[Step] / Bridge_Variance). Page saved by Craig at about 01:10.

**Seen on screen (FY2023, Metric = Gross Profit):** the waterfall reads correctly: Revenue about +3.6m over budget, COGS about -3.1m against, then small steps for Operating expenses, D&A, Interest and Tax, and a small blue Total = the FY2023 PAT variance (134,958 - 43,414 = 91,544). Revenue and COGS dominate the scale, so the small steps are hard to read; that is the honest picture (the budget is the prior year x 1.05 and FY2023 was a growth year), not a fault.

**To do (next session):**
1. Match colours: the waterfall's default increase/decrease colours are lighter than the Deneb chart's #16A34A (green) and #DC2626 (red). Set the waterfall's Increase, Decrease and Total colours to the same hex values (Total grey or blue to taste).
2. Rename the waterfall title from the default "Bridge_Variance by Step" to "Profit after tax: actual vs budget" and add a one-line caption saying the Deneb chart compares with prior year while the matrix and bridge compare with budget.
3. Add the KPI cards (Chart_Actual, Chart_PY, Chart_Variance, Chart_Variance_pct; colour rule on Chart_Favourable) if still wanted; see 14.1.
4. Optional: consider a bridge that starts from Gross Profit variance (merging Revenue and COGS) so the smaller steps are readable.
5. Housekeeping: remove docs/model-build-log.bak.md; consider committing the project to git; Sankey and monthly-chart reviews against the reference images (Craig).

**Lessons from this session (for the Financial Reporting in Power BI knowledge):**
- Measures and tables created through the Modeling MCP exist only in the open Desktop session until Craig saves; save before closing, and before handing the model to Claude Code (it reads the TMDL on disk).
- Writing into the docs folder while Desktop is open triggers the "files changed externally" banner. Cancel is the safe choice when the model and report files are unchanged.
- A Deneb visual's Values well must contain the grouping field (Dates[Month]); without it Deneb gets one row and shows a single total bar.
- Concat (vconcat) Vega-Lite views cannot use container sizing, so each panel has a fixed width; reduce it if the visual is narrower than the spec (Craig set about 700).

## 15. Chart styling round and DAX-versus-M documentation (29 Nov 2026)

### 15.1 Colours and gridlines
- **Matched colours:** the Deneb monthly chart's variance colours are the reference: green #16A34A, red #DC2626. The waterfall (native visual) is set by Craig in Desktop: Format > Visuals > Sentiment colors (Increase #16A34A, Decrease #DC2626, Total grey or #3B82F6 to taste).
- **Gridlines off:** Deneb chart (spec changed) and the waterfall (Format > Y axis > Gridlines off, X axis gridlines off).

### 15.2 Hatched prior year (Deneb)
- **Why a new spec:** the Rayfin app draws the prior-year bars with an SVG pattern (`<pattern>` rotated 45 degrees, 4 px, 1.5 px line; see src/components/trend-chart.component.tsx in income-statement-app). Vega-Lite has no pattern fill, so the Vega-Lite spec (docs/monthly-chart-spec.json) could only use a solid grey bar.
- **How it is done now:** docs/monthly-chart-vega-spec.json is a **Vega** (not Vega-Lite) spec. Each prior-year bar is a group mark with clipping switched on (clip is an encode property of the group, not a mark property: setting it on the mark definition did nothing, so the hatch spilled across the panel in the first test). Inside the group, a rule mark is drawn from a generated sequence (a data set made with the `sequence` transform: offsets -490 to 70 in steps of 5), each line running at 45 degrees; the clip cuts the lines to the bar. Result: a hatch like the app's, with a dark fill and grey lines.
- **Other changes in the Vega spec:** sizes follow the visual (autosize fit, padding, panel heights from signals), so no fixed width to edit; no gridlines; the same colours; labels in k and M; tooltips on the bars. The monthOrder data set fixes the Jan to Dec order.
- **Same fields:** Dates[Month], Chart_Actual, Chart_PY, Chart_Variance, Chart_Direction. The dataset must be called "dataset" (Deneb supplies it).
- **How to use:** in Deneb, create a visual with the language **Vega** (the existing visual is Vega-Lite; the provider is chosen when the spec is created, so make a new Deneb visual or use Deneb's Project setup if it offers the language switch), bind the same five fields, paste the spec, apply. The old Vega-Lite spec stays in docs as a simpler fallback.
- **Test:** rendered offline with made-up data at 900 x 520 and 640 x 400 (Vega 5 via vl-convert) before sending. The real Deneb rendering is still to be checked by Craig.

### 15.3 DAX-versus-M documentation
- New file docs/dax-tables-vs-mcode.md: why this model uses DAX calculated tables where the original uses M, how the two differ (engine, timing, style, joins, hand-typed data, documentation), the consequences, and a table-by-table walk-through of Accounts, BridgeAccounts, ChartOfAccounts, Budget_Facts, the DATATABLE switch tables, Sankey_Flows and the DAX columns on journal_transactions, each with the code, a reading of the DAX line by line, the original's M steps, and an illustrative M equivalent.
- The M equivalents are not run in Desktop; they are for comparison.
- Key finding: DAX calculated columns (JournalType, TaxLine, Amount) are invisible to Power Query, so a table built in M from journal_transactions (such as a budget generated from actuals) cannot use them without rebuilding them in M. This is the main practical cost of mixing the two.

## 16. Chart overlap fix, favourable measures and matrix icons (29 Nov 2026, evening)

### 16.1 Overlap between the variance panel and the comparison panel (Deneb)
- Symptom: with a negative variance month (Jan, Jun, Oct, Dec for Gross Profit FY2023) the red bar and its label ran down into the actual/prior-year chart below.
- Cause: both y scales in the Vega spec had `"domainMin": 0`. In Vega that pins the bottom of the axis at zero, so a negative value is drawn below the panel's own range instead of the axis stretching. Setting `zero: true` (already present) is all that is needed to keep the zero line in view.
- Fix: removed `domainMin` from the variance scale and the comparison scale (the second also protects metrics that go negative). Spec re-applied in Deneb and saved. docs/monthly-chart-vega-spec.json updated to match.
- Lesson: in Vega use `zero: true` and `nice: true`; do not use `domainMin: 0` on a scale that can hold negatives.

### 16.2 Why a stray "% Budget" row appeared under each group
- The matrix is Group > Line. Each group has a total line under it (ChartOfAccounts[Kind] = "Group"). FORMAT_PL_Actual, FORMAT_PL_Budget and FORMAT_PL_Variance blank that line on purpose; the numeric PL_Variance_pct does not, so a row survived with only the % filled in.
- Same cause for the 1643.5% type values: the numeric measure was used, where FORMAT_PL_Variance_pct shows "n/m" above 1000%.

### 16.3 New numeric measures (_Measures, folder Budget)
- PL_Variance_Fav = IF(NOT IsGroupTotalLine, [PL_Variance]), format #,0;-#,0;-
- PL_Variance_pct_Fav = IF(NOT IsGroupTotalLine, [PL_Variance_pct]), format 0.0%;-0.0%;-
- IsGroupTotalLine = ISINSCOPE(ChartOfAccounts[Line]) && SELECTEDVALUE(ChartOfAccounts[Kind]) = "Group" (same test as the FORMAT_ measures).
- Why numeric: icons and conditional formatting need a number; the FORMAT_ measures are text.
- Deviation from what I first suggested: I proposed a direction multiplier (+1 income, -1 cost). It was not needed. PL_Variance is already in journal sign (costs are stored negative), so positive is favourable for revenue and costs alike.
- Checked with a DAX query: equal to PL_Variance / PL_Variance_pct on every Detail line, blank on every Group line.

### 16.4 Icons in the matrix
- Cell elements > Icons on the PL_Variance_Fav column, Format style Rules, based on PL_Variance_Fav.
- The default rules are Percent of the column's min-to-max range, which gives wrong icons. Units must be Number.
- The dialog has no standalone "less than", only ranges (first box >= or >, second box < or <=), so each rule uses a very large bound:
  - >= -1000000000 and < 0 gives red down-triangle
  - > 0 and <= 1000000000 gives green up-triangle
  - Zero, blank and group-total lines get no icon.
- Icon alignment Middle; layout left of data.
- Stored in Income_Statement.Report/definition/pages/<monthly_chart page>/visuals/<matrix>/visual.json under objects.values (selector metadata _Measures.PL_Variance_Fav, matchingOption 0), as a Conditional with two cases returning 'TriangleHigh' and 'TriangleLow'. ComparisonKind 1 is >, 2 is >=, 3 is <, 4 is <=.
- Not yet done: the column header still reads PL_Variance_Fav; set a display name (for example "Variance") in the Values well. The % column has not been added back (use PL_Variance_pct_Fav).

### 16.5 Removing the extra Total row (and the group total row), and where the setting lives
- This is a visual setting in the report, not in the model, so it is in visual.json and not in the TMDL.
- Steps in Desktop: select the matrix > Format visual > Visual tab > Row subtotals (switch On) > Apply settings to: Per row level On > Row level: Group > Rows section > Show subtotal Off.
- What it writes (objects.subTotals, second entry): selector metadata "ChartOfAccounts.Group" with levelSubtotalEnabled = false. The first entry keeps rowSubtotals true, perRowLevel true, rowSubtotalsPosition 'Top'.
- This is a per-level switch, so the same recipe applies to any matrix with a hierarchy where a subtotal row repeats unwanted.
- Left over and now inert: objects.rowTotal still holds the dimmed font colour (theme colour 1 at 20 percent) that made the old Total row faint.
- Added to the matrix recipe in section 8: hide per-level subtotals this way rather than hiding the row with a font colour.

### 16.6 Trick: the invisible (zero-width) character
- Character: zero-width space, Unicode U+200B. It displays as nothing but is a real character, so LEN() counts it as 1 and two strings that look identical are different.
- Already used in this model: the ChartOfAccounts COGS line names carry one so they stay unique against the Revenue lines of the same name (Draft Products, Bottled Products and so on).
- Ways to produce it without copy and paste: DAX UNICHAR(8203); M Character.FromNumber(8203). Copy sources: invisible-characters.com, emptycharacter.com.
- Typical uses: a unique-but-identical label, a column header that looks blank, an axis or legend title that must be non-empty.
- Caution: it is invisible in editors too, so note where it has been used (as here) and prefer the UNICHAR(8203) form in code.

### 16.7 Icon-only column in a matrix (idea, not yet built)
- Cell elements > Icons always draws the icon next to the value; there is no "icon only" option in the matrix. In the dialog "What field should we base this on?" only lists numeric fields that are in the Values well, so a text FORMAT_ measure cannot drive its own icon.
- Workaround to build if wanted: a numeric measure (for example PL_Variance_Icon, same as PL_Variance_Fav) with the format string ;;; so the number prints as nothing, then put the icon rules on that column and give the header the zero-width character.

### 16.8 Icon-only column: PL_Variance_Icon (built, working)
- PL_Variance_Icon = [PL_Variance_Fav], format string ;;; (prints nothing for positive, negative or zero). Folder Budget.
- In the matrix it is the third Values column, with the header display name set to the zero-width space (U+200B), so the header looks blank (see 16.6). The icon rules from 16.4 sit on this column (Number units, -1000000000 to 0 red down-triangle, 0 to 1000000000 green up-triangle, Apply to Values and totals). The visible number comes from the FORMAT_ column next to it.
- Value column order in the saved visual: FORMAT_PL_Actual, FORMAT_PL_Budget, PL_Variance_Icon, FORMAT_PL_Variance, FORMAT_PL_Variance_pct. PL_Variance_Fav is no longer in the visual (the measure stays in the model).

### 16.9 Matching font colour for the variance columns: PL_Variance_Colour
- Measure returns a hex string from the sign of PL_Variance_Fav: above 0 returns green, below 0 returns red, otherwise blank (default font colour). One measure serves both the variance and the variance % columns because they share a sign.
- Applied under Format > Cell elements > Font colour > fx > Format style Field value > PL_Variance_Colour, on FORMAT_PL_Variance and FORMAT_PL_Variance_pct. Saved in visual.json as fontColor with a Measure reference to PL_Variance_Colour.
- Colour history: first #16A34A / #DC2626 (same as the chart fills), too dark on the dark background; then #4ADE80 / #F87171; final #86EFAC (light green) and #FF8F8F (light red), because bold subtotal rows read darker. The chart and waterfall fills stay at #16A34A / #DC2626 on purpose: filled bars need less contrast than text. If it needs adjusting, change the two hex values in the measure only; both columns follow.
- Gotcha (caught twice): group rows are subtotals in this matrix, so conditional formatting set to Values only skips them. Set Apply to Values and totals in each fx dialog (icons and font colour).

### 16.10 State of the subtotal setting in the saved file (for the recipe in 16.5)
- objects.subTotals now holds: rowSubtotals true, perRowLevel true, position Top; ChartOfAccounts.Group levelSubtotalEnabled false; ChartOfAccounts.Line levelSubtotalEnabled true (explicit); plus an empty Column entry.
- It took a few attempts to get right because the per-row-level settings are easy to leave on the wrong level in the Row level dropdown. If extra rows return after adding or removing fields from the Values well, re-check that Group is off and Line is on, in that order.
- Faster than clicking: this block can be checked or edited directly in the matrix's visual.json (with Desktop closed or the report reloaded).

### 16.11 Saved state, 29 Nov 2026, 21:35
- Model: _Measures has PL_Variance_Fav, PL_Variance_pct_Fav, PL_Variance_Icon, PL_Variance_Colour (all Budget folder).
- Matrix on monthly_chart: icons, coloured variance and variance %, no stray rows, no grand total. Deneb chart overlap fixed. Everything saved in Desktop at 21:35.
- Still open: waterfall title still reads Bridge_Variance by Step; one-line captions per chart; optional KPI cards; check old Vega-Lite visual is deleted; bridge from Gross Profit; Sankey variance colouring; delete docs/model-build-log.bak.md; commit to git; check Fabric trial expiry (about 8 Dec).

## 17. Waterfall title and chart captions (29 Nov 2026, 21:45)

### 17.1 What changed and how
- Done by editing the report files directly (PBIR), not in the Desktop UI, with a backup of the waterfall's visual.json in docs/backup-2026-11-29-captions/. Desktop shows the "files changed externally" banner; Apply is safe here because everything was saved at 21:35.
- Waterfall (visual eb1032105529242ea123): title set to "Profit after tax: actual vs budget" (was the automatic "Bridge_Variance by Step"), subtitle "Variance to budget by step. Green = favourable, red = adverse." Stored under visualContainerObjects.title and .subTitle.
- Two new text boxes (visual folders c4a1b2c3d4e5f60718a1 and ...a2), Segoe UI 11pt, 28 px high, sitting in the gap above each chart:
  - Above the matrix: "Actual vs budget for the selected period. Green up-arrow = favourable, red down-arrow = adverse."
  - Above the Deneb chart: "Selected fiscal year (white) vs prior year (hatched). Top bars = variance to prior year."
- Why captions: the page mixes two comparisons (prior year in the Deneb chart, budget in the matrix and bridge), which is easy to misread without a one-line label.

### 17.2 To check after Apply
- Caption boxes overlap the slicer and title rows by about 3 px; if a slicer click is blocked, move the caption down a few pixels.
- Text colour is the theme default; if it is too bright or too dim, set it in the text box formatting.

### 17.3 Idea for tomorrow: flyout filter panel
- Craig's idea: an icon on the page that opens a panel containing the MonthYear slicer and the Month / YTD (Period) slicer, and hides it again.
- Native way: a bookmark pair (panel hidden / panel shown) with a button toggling between them, with the slicers and a background shape grouped in a selection-pane group. Optionally the panel slides in using the bookmark's visibility settings.
- Page to apply it to: budget_vs_actual (the Period and MonthYear slicers already exist there). To discuss: whether the flyout should also drive the monthly_chart page (slicer sync), and whether FiscalYear should be in the same panel.

## 18. Standard slicer set and page filters for Tax and Year start (30 Nov 2026)

### 18.1 Decision
- Standard slicer set on the budget_vs_actual and sankey pages: FiscalYear, Month, Period (all single select). The sankey page was the reference.
- Tax (Corrected / Original) and Year start (Exclude / Include) are no longer slicers on these pages. They are page filters, set to Corrected and Exclude. Reason: both exist only because of how the demo data behaves (the manufactured tax plug, section 10, and the 1 January year start journals, section 3), so they are technical settings, not something a report reader should switch. They stay changeable in the Filters pane.
- Why a page filter works: the measures read the settings with SELECTEDVALUE from the disconnected tables Switch_Tax and Switch_YearStart, which also reads a filter (not only a slicer). The numbers do not change (Revenue FY2024 still 24,510,074 on budget_vs_actual).
- Earlier mix-up: budget_vs_actual briefly held MonthYear plus Period only; FiscalYear and MonthYear on one page would conflict (both filter DatesSlicers, so for example FY2024 with Jan-23 matches nothing). Using FiscalYear + Month, as on the sankey, avoids it.

### 18.2 Changes made
- budget_vs_actual: the Tax and Year start slicers deleted. The two page filters (Switch_YearStart = Exclude, Switch_Tax = Corrected) had already been added by Craig in Desktop and are in the saved page.json under filterConfig.
- sankey: the same two page filters added to page.json (copied from budget_vs_actual, new filter names); slicers sankey_slicer_tax and sankey_slicer_yearstart deleted.
- Deviation from the plan: the plan was click-through guidance; since the slicer set was settled and the edit is mechanical, it was done in the report files instead. Deleting the four slicer folders needed Craig's permission to delete files in this project folder for the session.
- Backups of both pages before the change: docs/backup-2026-11-30-flyout/ (budget_vs_actual and sankey).
- Page filters live in page.json under filterConfig.filters, each a Categorical filter with an In condition on the Option column.

### 18.3 Next
- Flyout panel on both pages: an icon button, a grouped panel (FiscalYear, Month and Period slicers on a background shape) and two bookmarks (panel hidden, panel shown, set to ignore data so selections are not reset).

## 19. Flyout filter panel (30 Nov 2026) - in progress

### 19.1 Design (agreed 30 Nov)
- Left icon rail, like the Report / Table / Model view rail in Desktop: a slim dark strip with a filter icon. Clicking it opens a panel beside the rail holding the FiscalYear, Month and Period slicers; clicking again (or a close X) hides it.
- Built with native features: two bookmarks per page ("Filters closed", "Filters open") that differ only in visibility of the panel group and which icon state shows; both set to ignore data so slicer selections survive the toggle; one button per state.
- Build on budget_vs_actual first, then copy to the sankey page (bookmarks are created per page).

### 19.2 Stage 1: static layout (done in the report files, budget_vs_actual)
- New visuals: flyout_rail (rectangle, x0 y0, 56 x 1080, #161616), flyout_panel (rounded rectangle, x56 y94, 262 x 340, #242424, outline #3A3A3A), flyout_title (text box "Filters", Segoe UI Semibold 14pt).
- Slicers moved into the panel (x72, 230 wide): FiscalYear y146, Month y224, Period y302. z-order 8000 and above so they sit over the matrix.
- Matrix and title text box moved to x70 and widened to 1825 (were x139, 1756) to use the space the slicer strip used.
- Backups: docs/backup-2026-11-30-flyout-before-layout/ (page before the layout) and docs/backup-2026-11-30-flyout/ (both pages before the filter change).
- Until the bookmarks exist the panel is always visible and overlaps the left edge of the matrix; that is expected.

### 19.3 Still to do (guided in Desktop)
- Filter icon buttons (closed and open states), close X, the two bookmarks (ignore data), grouping panel items as "Filter panel" in the Selection pane, then repeat on the sankey page.

### 19.4 Stage 2: icons, grouping and bookmarks on budget_vs_actual (30 Nov 2026, evening)
- Icons: SVG funnels in docs/icons (filter.svg grey, filter-active.svg teal with accent bar), inserted as two Image visuals at x0 y94, 56 x 56, Image fit Fit, alt text set in the Alt text box (there is no on/off switch for alt text; paste straight in). The SVG renders fine in the Image visual.
- filter_panel group: the three slicers, the "Filters" text box and the panel card, grouped in the Selection pane so one eye controls the panel. The rail stays outside the group so it is always visible.
- Bookmarks, both: Data off (suppressData true) so slicer choices are not reset when toggling; Display on; Current page; Selected visuals (applyOnlyToTargetVisuals true) so opening the panel does not disturb the matrix sort or expand state. Why not All visuals: it also records the matrix's display state.
- Filters closed: group hidden, teal icon hidden, grey icon visible. Filters open: group visible, teal icon visible, grey icon hidden.
- Wiring: grey funnel -> bookmark Filters open; teal funnel -> bookmark Filters closed (visualLink type Bookmark on each image).
- Found in the saved files and fixed by editing them (backups in docs/backup-2026-11-30-bookmarks/):
  - The Selection pane names were the wrong way round (the one called icon_filter held the teal file); titles swapped to match.
  - The first bookmark was saved as Selected visuals but with an empty target list (the three items were not selected when it was added), so it would have applied to nothing; target list filled with the group and both icons.
  - The second bookmark was created by copying the first and flipping the visibility entries, then registered in bookmarks.json. The format was taken from the bookmark Desktop wrote (schema bookmark 2.2.0).
- Test in Desktop: actions need Ctrl + click in edit mode (plain click only works in reading view).

### 19.5 Flyout tested and working on budget_vs_actual (30 Nov 2026, 22:49)
- Tested in Desktop with Ctrl + click: panel opens and closes, slicer selections and the matrix are untouched. Saved.

### 19.6 Flyout copied to the sankey page (written into the report files)
- Same pieces as budget_vs_actual: rail (sankey_flyout_rail), grouped panel (sankey_filter_panel holding sankey_flyout_panel, sankey_flyout_title and the FiscalYear, Month and Period slicers), the two icon images (sankey_icon_filter grey opens, sankey_icon_filter_active teal closes), the Deneb visual and title moved to x70 and widened to 1825.
- The existing sankey slicers were moved into the group (positions are relative to the group) rather than duplicated, so their saved selections carry over.
- Bookmarks: "Sankey filters closed" (d4e5f6a7b8c9d0e1f203) and "Sankey filters open" (d4e5f6a7b8c9d0e1f204), built from the bookmark Desktop wrote on budget_vs_actual with the section, visual names and page filter names changed. Same options (Data off, Selected visuals).
- The page filters (Tax Corrected, Year start Exclude) are unchanged.
- Backups before the change: docs/backup-2026-11-30-sankey-flyout/.
- Process note: the first run of the script timed out part-way (OneDrive file writes); every step rewrites a file, so it was safe to run again, and the second run completed. Worth knowing when scripting into a OneDrive-synced folder.

### 19.7 Sankey icons not visible after the copy (30 Nov 2026, 23:05)
- Symptom: on the sankey page the rail and panel showed, but no funnel icon (Selection pane: Shape at the top of the layer order).
- Cause: I copied the rail with its original layer value (z 8000) from the first layout, while on budget_vs_actual Desktop had since re-ordered the layers (rail z 2000, icons z 3000 and 4000, group 5000). On the sankey page the solid rail sat on top of the icons and hid them.
- Fix: sankey_flyout_rail set to z 2000 and tab order 2000, matching budget_vs_actual.
- Lesson: when copying visuals between pages, copy the saved z-order values from the page as it now is, not from the original build step; layer order is part of the layout.

### 19.8 Status, 30 Nov 2026, 23:07
- Flyout filter panel finished and tested on budget_vs_actual and sankey (Ctrl + click in Desktop; plain click in reading view or when published). Saved at 23:05.
- Both pages: FiscalYear, Month and Period in the panel; Tax (Corrected) and Year start (Exclude) as page filters.
- Not done: monthly_chart still has its own FiscalYear and Metric slicers on the page; the same flyout could be applied there if wanted.
- Still open (housekeeping): delete docs/model-build-log.bak.md; commit the project to git; check the Fabric trial expiry (about 8 Dec); optional KPI cards, bridge from Gross Profit, Sankey variance colouring.
- 30 Nov 2026, 23:18: deleted the stray docs/model-build-log.bak.md (an old backup copy of this log; the log itself is unchanged).


## 20. Income statement variance waterfall (Deneb) - new tab (1 Dec 2026)

### 20.1 Request and decisions
- Craig's request (1 Dec, 13:10): a Zebra BI style vertical waterfall at group level (Actual, Budget, running variance waterfall, delta % lollipop) for the budget years only (FY2022 to FY2024), with a 12 month view showing a feint red/green bar per month coloured by variance to budget. Bring through slicers, but only FiscalYear and Period. Built entirely in Deneb.
- Decisions agreed in chat: (a) it goes on a NEW tab, not on income_statement; (b) everything is Deneb, no matrix and no field parameters; (c) the Annual / 12 months toggle is a slicer on the new page, not in a flyout; (d) green up triangle / red down triangle in front of variances; larger bold subtotal rows; no row gridlines and no dashed connectors.
- Why a toggle and not the matrix expand icon: Deneb cannot see the matrix expand state, so the view has to come from a field a slicer can set.
- Deviation from the plan in the first reply: I suggested the toggle might live in the flyout; Craig asked for it above the visual instead.

### 20.2 Prototype (offline, vl-convert render of real FY2023 numbers)
- Spec built by a Python script that writes a Vega v5 spec; dataset fields expected: Group, CategoryID, PL_Actual, PL_Budget, PL_Variance, PL_Variance_pct (to be repointed to the WF_ measures below).
- Waterfall steps tie exactly to the Profit After Tax variance (FY2023: +91,544).
- Polish applied after review: thin row rules and dashed connectors removed, bar labels always placed to the right of the bar (negative labels collided with the zero line), delta % column narrowed and its axis padded so labels such as +135.3% fit, subtotal rows font 15 bold.

### 20.3 Model changes (made live via the Power BI Modeling MCP, saved by Craig)
- New calculated table Switch_View (DATATABLE: Annual = 1, 12 months = 2). Option sorted by Sort. Same pattern as Switch_Tax. Default is Annual.
- New measures in _Measures, display folder Waterfall:
  - WF_View = SELECTEDVALUE(Switch_View[Option], "Annual")
  - WF_Actual / WF_Budget: Annual = CALCULATE([PL_Actual] or [PL_Budget], REMOVEFILTERS(DatesSlicers[Month])); 12 months = [PL_Actual] or [PL_Budget] unchanged.
  - WF_Variance = WF_Actual - WF_Budget when either is non-zero (journal sign, positive = favourable).
  - WF_Variance_pct = DIVIDE(WF_Variance, ABS(WF_Budget)).
- Why one dataset for both views: DatesSlicers[Month] goes in the Deneb Values well. In Annual view REMOVEFILTERS repeats the full-year figure on every month row and Vega keeps one row per group; in 12 months view each row is that month. Period (Month / YTD) therefore only changes the 12 month view: Month = that month's variance, YTD = cumulative variance to that month. In Annual view it has no effect because no month is selected.
- Test (FY2023, DAX query): Annual Revenue actual 24,291,463 and variance +3,637,396, Profit After Tax variance +91,544 (match the prototype); 12 months Jan Revenue variance -134,620, Feb +249,751 (match the matrix months).
- FiscalYear must be a single selection and limited to 2022 to 2024 (visual level filter on the slicer), because MinDate uses SELECTEDVALUE(FiscalYear) and budget only exists for those years.

### 20.4 Page build (1 Dec 2026, files written by Claude, model saved 13:41)
- Backup first: docs/backup-2026-12-01-waterfall (copy of Income_Statement.Report/definition).
- New page `waterfall` (pages/waterfall, appended to pages.json and made the active page): wf_title (textbox, 44pt), wf_slicer_view (Switch_View[Option], single select, default Annual), wf_slicer_fiscalyear (dropdown, single select, default 2023), wf_slicer_period (Switch_Period[Period], default Month), wf_deneb (Deneb, Vega 6.4.0).
- Page filters: Switch_YearStart = Exclude and Switch_Tax = Corrected (same as sankey / budget_vs_actual), plus DatesSlicers[FiscalYear] in 2022, 2023, 2024 so the FiscalYear slicer only offers budget years.
- Deneb Values well (field names the spec expects): ChartOfAccounts[Group], ChartOfAccounts[CategoryID], DatesSlicers[Month], DatesSlicers[Period] (month number 1-12), and measures WF_View, WF_Actual, WF_Budget, WF_Variance, WF_Variance_pct.
- One spec drives both views: docs/income-waterfall-vega-spec.json (generated by docs/income-waterfall-build.py; offline renders docs/income-waterfall-annual.png and docs/income-waterfall-12months.png). Annual view: Actual, Budget (costs shown positive), running variance waterfall that ties to the Profit After Tax variance, variance % lollipop capped at +/-100% with n/m beyond 1000%. 12 months view: one cell per month with a feint (38 percent opacity) green/red bar scaled per row, a triangle and the signed variance. Subtotal rows are larger and bold, no row gridlines, no dashed connectors.
- Quoting: the spec is stored as a DAX string literal, so every single quote in the spec is doubled when written to visual.json (same as the sankey).
- Deviations: Vega 6 schema used (to match Deneb 6.4.0 used on the sankey); an earlier draft had the 12 month bars filling the whole cell height, changed to a lower band with the value above it because the numbers were unreadable over the bars.

### 20.5 Round 2 after first review (1 Dec 2026, evening)
- Craig's feedback: fonts too small; 12 months view should show the monthly ACTUALS (not variances) as a heat map, green = ahead of budget, red = behind, lighter = just missed, darker = missed badly. I had misread the request in 20.4 (feint variance bars).
- Bug found from Craig's snips: WF_Actual / WF_Budget Annual branch only removed DatesSlicers[Month], but Deneb also groups by DatesSlicers[Period] (month number), so the Period filter survived and the Annual view showed a single month (Month setting) or the least-negative cost (YTD, because Vega took the max across months of negative costs). Fix: REMOVEFILTERS(DatesSlicers[Month], DatesSlicers[Period]) in both measures. Checked: Annual FY2023 Cost of Goods Sold = -18,077,405 and Revenue variance +3,637,396 on every month row.
- What Period does: Month = each month on its own; YTD = running total from fiscal year start to that month (actual, budget and variance). It only matters in the 12 months view; in Annual the full year is shown either way.
- Spec changes (docs/income-waterfall-build.py regenerates it): Annual fonts 18 labels / 21 bold subtotals / 16 headers / 17-19 values; label column widened (actX 440, budX 560, waterfall from 600); 12 months view is now a heat map of actuals (costs shown positive), cell fill green/red by sign of variance, opacity = 0.14 + 0.66 x min(1, |variance / budget| / heatCap) with heatCap = 0.30 (signal in the spec, one value to tune); cells with no usable budget are neutral grey; tooltip shows actual, budget, variance and variance %.
- Backup of the page before this change: docs/backup-2026-12-01-waterfall-v1.

### 20.6 Round 3: unrounded monthly actuals and blank months (1 Dec 2026, evening)
- Craig's feedback: font size and colours good; (1) Depreciation cells missing for Jul to Sep 2023 in the 12 months view; (2) k/M rounding gave a lot of "0k" in the small rows, wanted full unrounded numbers like the matrix on income_statement, with the font adjusting to fit.
- Cause of (1): in those months there are no actual postings, so WF_Actual is blank, and the spec dropped any cell whose actual was blank. The budget exists, so the month is genuinely "nothing spent against a budget". Fix: keep the cell when actual OR budget exists, show 0, and take the variance as minus the budget (favourable for a cost, green).
- (2): 12 months cells now show whole numbers with thousands separators, negatives in brackets like the matrix (e.g. (493,854)); the font steps down for long numbers (more than 7 characters 16pt, more than 9 characters 14pt, otherwise 17/19pt bold for subtotals) so values up to 24,291,463 fit; label column narrowed slightly (mX0 420) to give the cells more width. The Annual view keeps k/M (offered to switch if wanted).
- Backup of the page before this change: docs/backup-2026-12-01-waterfall-v2. Files changed: wf_deneb/visual.json (spec only), docs/income-waterfall-vega-spec.json, docs/income-waterfall-build.py, offline renders.
- Correction (19:10): the first write of round 3 did not take. The staged copy of the spec that was committed to docs was a stale earlier version (the same staging filename had been reused, so the old content was sent), and wf_deneb/visual.json was built from it, so Craig's snip still showed the k/M format. Re-staged under new file names, verified the spec in docs now contains the txt field, and rebuilt visual.json from it. Lesson: after writing a file to the device, grep it for a new marker before telling Craig to Apply.

### 20.7 Round 4: coloured numbers, Bristol Traders title, filter flyout (1 Dec 2026, 22:xx)
- Craig's decision: the heat-map background is noisy; the earlier monthly_chart page already showed the answer, so in the 12 months view the NUMBERS are coloured by variance to budget instead of the cell background. The full unrounded numbers stay. The page title becomes "Bristol Traders" (as on the other pages) and the slicers move into the same flyout filter used on budget_vs_actual and sankey, containing only the slicers that drive this visual (View, FiscalYear, Period).
- Spec: no cell backgrounds; number fill light green #86EFAC when variance is favourable, light red #FF8F8F when adverse (the same two colours as the budget_vs_actual matrix), plain white when on budget or no budget. One font size (18 bold for subtotals, 18 regular for others) for every cell, which also removes the stepped font sizes noted in 20.6. Label column narrowed (mX0 350) because the empty strip beside the labels was wasted; each month cell is now about 120px wide, enough for 24,291,463 at 18pt. Tooltip on the number shows actual, budget, variance and variance %.
- Page structure (files copied from the sankey flyout with sankey_ renamed to wf_): wf_flyout_rail (z 1000), wf_icon_filter (grey, opens, links bookmark e5f6a7b8c9d0e1f20315 "Waterfall filters open"), wf_icon_filter_active (teal, closes, links bookmark ...0314 "Waterfall filters closed", hidden in the base state), group wf_filter_panel (hidden in base state, holds wf_flyout_panel, wf_flyout_title and the three slicers at relative positions: View y52, FiscalYear y175, Period y253; panel height 380). Bookmarks use applyOnlyToTargetVisuals with targetVisualNames wf_filter_panel, wf_icon_filter_active, wf_icon_filter, and carry the page filters (Switch_YearStart Exclude, Switch_Tax Corrected) like the sankey ones. bookmarks.json lists the two new bookmarks.
- Deneb moved up to x70 y94 (w1825, h986) now the slicer strip has gone; wf_title (Bristol Traders, 44pt) and a caption textbox (wf_caption) added as on the other pages.
- Open point for Craig: the Annual / 12 months switch is now behind the filter icon. It is the main control on this page, so one alternative is to keep that one slicer visible beside the title and leave FiscalYear and Period in the flyout (a small file move; not done unless Craig asks).
- Backup before this change: docs/backup-2026-12-01-waterfall-v3 (waterfall page, bookmarks folder, pages.json). The spec was staged under new file names and checked in docs (grep goodText) before visual.json was rebuilt, per the lesson in 20.6.

### 20.8 Round 5: dynamic page title (1 Dec 2026, 22:50)
- Craig's request: the title should show the selected year and view, e.g. "Income Statement 2023 - Annual Results" or "... - 12 Month View", driven by the FiscalYear and view slicers. A textbox cannot show a measure, so wf_title was changed from a textbox to a Card visual showing a new measure.
- New measure _Measures[WF_Title] (display folder Waterfall): VAR Y = SELECTEDVALUE(DatesSlicers[FiscalYear]); VAR V = IF([WF_View]="Annual","Annual Results","12 Month View"); RETURN "Income Statement " & COALESCE(FORMAT(Y,"0"),"(select a year)") & " - " & V. Tested: FY2023 Annual = "Income Statement 2023 - Annual Results"; FY2022 12 months = "Income Statement 2022 - 12 Month View". Model saved by Craig (22:48) before the file change.
- wf_title card: legacy card visual, value 40pt Calibri #F0F0F0, category label, title, background and border off, 900px wide. Note: a card centres its text inside its box; the box is sized to the text so it should look left aligned. If it does not, options are a narrower box or switching to the new card visual with a left alignment setting.
- Backup before the change: docs/backup-2026-12-01-waterfall-v4.

### 20.9 Round 6: title on one line (1 Dec 2026, 23:00)
- Craig's review of 20.8: the card was too complex (text cut off at first, gap at the start because a card centres its text). What he wanted: the plain "Bristol Traders" text at the usual size, then straight after it, on the same line and slightly smaller, the dynamic heading.
- Change: wf_title is again a plain textbox (Bristol Traders, 44pt Calibri, box narrowed to 345px so it does not overlap); a new card wf_heading (26pt Calibri, #D0D0D0, no title/background/border) sits to its right at x410, y26, 620px wide, showing the WF_Title measure ("Income Statement 2023 - Annual Results" / "... - 12 Month View"). A textbox cannot show a measure, so two visuals side by side is the simplest way to get a static part and a dynamic part on one line.
- Known limitation: a card centres its text in its box, so there can be a few pixels of gap before the heading and it can shift slightly between the two views because the texts differ by one character. Fix options if it bothers Craig: shrink the box width, or move to the newer card visual that has an alignment setting.
- Backup before the change: docs/backup-2026-12-01-waterfall-v5.
- 23:05 adjustment: Craig's snips showed the heading sitting low and its bottom clipped (the card box was only 46px tall and the caption textbox overlapped its lower edge). wf_heading moved to y8 and made 60px tall (centre y38) so the text sits at the same middle height as Bristol Traders and has room to render.

## 21. Variance % lollipop in the budget_vs_actual matrix (2 Dec 2026)

### 21.1 Request and decision
- Craig asked for a lollipop variance chart on budget_vs_actual, keeping the Variance and Variance % numbers because some readers prefer numbers and use the visual only as a guide.
- Options considered: (a) Deneb beside the matrix, which would need row-for-row alignment with a scrolling, expandable matrix and breaks as soon as a group is expanded or scrolled; (b) rebuild the whole matrix in Deneb (loses scrolling, expand/collapse, column resizing, about 60 rows); (c) an SVG image measure as an extra matrix column (chosen). The picture sits on the same row as the numbers and scrolls and expands with the matrix.
- Scale decision: variance % only (capped at plus or minus 100%), because absolute variances differ too much between a group total and a small line to share one scale.

### 21.2 Model
- New measure _Measures[PL_Variance_Lollipop] (display folder Budget, data category ImageUrl). It returns a data:image/svg+xml;utf8 URI, 200 x 24: grey zero line at x100, stem and dot from zero to the variance % (clamped to plus or minus 100%, 88 px per 100%), light green rgb(134,239,172) when favourable and light red rgb(255,143,143) when adverse (the same shades as the matrix text colours), dot filled with the dark background colour. Built on PL_Variance_pct_Fav so group-total lines are blank exactly as for the icon and colour measures. rgb() is used instead of hex because # would have to be URL encoded in a data URI.
- Test: Bottled Products FY2023 variance % +3.0% returned a short green stem to x103.

### 21.3 Report
- budget_vs_actual matrix d2fc803937ea30003bb6: added the measure as a fifth value column with header "Δ % Budget" and a column width of 230. The four number columns (FORMAT_PL_Actual, FORMAT_PL_Budget, FORMAT_PL_Variance, FORMAT_PL_Variance_pct) are unchanged. Backup: docs/backup-2026-12-02-lollipop. Craig had saved the model (11:32) before the file edit.

### 21.4 Lollipop sizing, BvA_Title and heading (2 Dec 2026)

**Why:** Craig wanted a longer stick and the same "Bristol Traders" + dynamic heading set-up as the waterfall tab, so the user can see what the slicers are set to.

**Lollipop (what/how/why)**
- PL_Variance_Lollipop SVG redrawn at 400x24 (centre line x=200, stick scale 180 per 100%, clamped at +/-100%) so a long stick has room.
- Finding: widening the SVG alone changed nothing. The matrix draws pictures at its own size: Format > Visual > Image size (Height/Width, 8-512 px). Saved PBIR properties on the matrix `objects.values`: `imageHeight` and `imageWidth` (Literal "26D"/"400D"). Craig set Height 26, Width 400 (max is 512).
- Pitfall: if the Image size change is not SAVED before I write report files and Craig clicks Apply, Desktop reloads from disk and the unsaved change is lost. Rule: save first, then Apply.
- Pictures are clipped to their own cell, so a stick cannot spill into the neighbouring column. At -100% the stick stops 20 px short of the cell edge (values beyond -100% are clamped).

**BvA_Title (measure, folder Budget)**
- Text: "Budget vs Actual <year> - <Full year | Mon | YTD to Mon | Mon to Mon>", driven by DatesSlicers[FiscalYear]/[Month]/[Period] and Switch_Period. A DAX variable called `Scope` is reserved, so it is `PeriodText`.
- Deviation/trick: a legacy card always centres its text and has no alignment option (confirmed in Format > Callout value), so short headings floated away from "Bristol Traders". Fix: the measure pads the period text with trailing non-breaking spaces (UNICHAR(160), (10 - LEN) x 2) so every heading is about the same width and starts in the same place. Approximate, not exact, because the font is proportional.

**Report (budget_vs_actual)**
- Title textbox 303c92b808a92f6c19ba narrowed to w345 (as wf_title). New card `bva_heading`: _Measures.BvA_Title, Calibri 26pt #D0D0D0, no title/background/border, x410 y2 w400 h76 (first y8/h60/w760, then w440, which clipped the descender of "g" at h60).
- Backup before changes: docs/backup-2026-12-02-heading-bva.

**Blank column header (2 Dec, 13:05)**
- Craig wanted no header over the lollipop column. An empty or whitespace-only display name (including U+00A0) makes the matrix fall back to the field name (`PL_Variance_Lollipop`). Fix: rename the field for this visual to the Braille blank U+2800, which looks empty but is not whitespace.
- Final state: heading card OK, lollipop Image size 26x400, blank header, saved 13:05. Next steps: Git commit, then Fabric (Fabric trial ends ~31 Dec; reminder set 23 Dec).

## 22. Tidy-up before Git (3 Dec 2026)

### 22.1 Tab changes and project rename (Craig, then Claude)
- Craig renamed the waterfall tab to `income_statement`, made it the first tab and removed the old matrix tab of that name. Tab order is now income_statement, monthly_chart, sankey, budget_vs_actual (the older sections that mention the previous income_statement matrix describe a page that no longer exists).
- Renamed (Desktop closed) to `income-statement-trading-company.pbip` / `.Report` / `.SemanticModel` (kebab-case to match `bristol-quality-of-life` in the case-studies repo; a second project for a service company will follow). Changed: the three names, `artifacts.report.path` in the .pbip, `datasetReference.byPath.path` in `definition.pbir`, and `displayName` in both `.platform` files ("Income Statement - Trading Company"). Backup before the change: `docs/backup-2026-12-03-prerename`. Opened afterwards: identical.

### 22.2 DataFolder parameter (decision: option B, OneDrive stays the master copy)
- Problem: four queries (Journals_Source, journal_transactions, sage_category, sage_goup) hard-coded `C:\Users\craig\OneDrive - ...\Income Statement\Accounts.xlsx`, which breaks for anyone who clones the repo.
- Fix: Power Query parameter `DataFolder` (text, ends with a backslash) and `File.Contents(DataFolder & "Accounts.xlsx")` in all four. Made live through the Power BI Modeling MCP (CreateParameter, Update on the named expression and three partitions).
- Check: totals before and after a full refresh were identical (journal rows 354,602; debit 951,621,331.87; credit 951,467,115.66; 744 categories; 11 groups; FY2023 actual 134,957.98; budget 43,414.39).
- Why option B: Craig keeps experimenting in the OneDrive master and only updates the repo when a stage is complete, with notes. The repo copy gets its DataFolder value changed to the repo path at copy time; clones change that one value.
- Note: the MCP warned that column mappings were not updated; none were needed because the output columns did not change.

### 22.3 Screenshots for the repo (3 Dec 2026, 18:10)
- Craig snipped five pages (income_statement annual and 12 months, monthly_chart, sankey, budget_vs_actual), all FY2023, flyout closed. Saved as `docs/images/01-...png` to `05-...png` and embedded in `README.md` with a short caption each, so someone without Power BI can see what the project does.

### 22.4 Future work (logged at Craig's request, 3 Dec 2026)
- **Sankey heading:** the sankey page has no heading showing the current selection (year and period), unlike the other three pages. Add a heading card like `BvA_Title` / `WF_Title` (a new `Sankey_Title` measure).
- **Page navigation:** look at navigation between the tabs together (for example buttons or a navigator), for a later session.
- Service company income statement: separate project, own folder in the repo.

### 22.5 Committed and pushed to GitHub (3 Dec 2026, 18:32)
- Project copied into `C:\github\case-studies\income-statement-trading-company` (OneDrive stays the master copy). Left out: the `backup-*` folders, local `.pbi` cache and settings, and the old sankey reference and screenshot PNGs. In the repo copy only, `DataFolder` points at the repo path.
- Gotcha: some OneDrive files were online-only and could not be read from the shell ("Invalid argument"); they were staged through the device tool instead. Git also leaves `.lock` files in `.git` on this setup, so they were removed after the commit.
- Commit `223a6d6` (author set to match earlier commits), pushed with `git push origin main` (5866b27..223a6d6).
- Updating the repo later: change the master in OneDrive, add a log note, copy the changed files across (keep the repo's `DataFolder` value), commit, push.

### 22.6 Root README preview and where we stopped (3 Dec 2026, 18:46)
- The repo's root README showed only a Bristol Quality of Life image. Replaced with a side-by-side preview of both projects (commit `31a41eb`, pushed). Nothing was loose in the repo: the image already lived in `bristol-quality-of-life/docs/images`; only the root README embedded it.
- Open items: (1) clean-up pass on this trading company project; (2) new project, Income Statement - Service Company, in its own folder; (3) sankey selection heading; (4) page navigation; (5) load into Fabric and check the Fabric trial (ends about 31 Dec, reminder set for 23 Dec) and whether rayfin-todo / income-statement-app need Rayfin functions or file storage, which Pro cannot run.

## 23. Slow open, two-tier red/green and sankey heading (5 Dec 2026)

### 23.1 Slow refresh and banners when opening the file
**Symptoms (Craig):** on open, banners "One or more calculated objects need to be manually refreshed" and "Some of the tables have incomplete or no data"; "Refresh now" takes a very long time; afterwards "There are pending changes in your queries" and Apply changes.

**Findings (measured through the Power BI Modeling MCP):**
- Refreshing only `journal_transactions` (Power Query, 354,602 rows from the 15 MB Accounts.xlsx) took about 4 to 7 seconds. A Full refresh of the whole model ran past 140 seconds, so the time was not in the Excel load.
- Cause: calculated column `journal_transactions[EntryDebit] = CALCULATE ( SUM ( Debit ), ALLEXCEPT ( journal_transactions, JournalEntryID ) )` is evaluated once per line (354,602 times). Timing 2,000 lines took 0.3 s, so about 1 minute for the table, on top of everything that depends on it (`JournalType`, `Budget_Facts`, ...). Only 844 lines are dated 1 January and only those need it (JournalType uses it only for 1 January).
- **Fix 1:** `EntryDebit` now evaluates only for 1 January lines (`IF ( MONTH ( date ) = 1 && DAY ( date ) = 1, CALCULATE ( ... ) )`), blank elsewhere. A Calculate refresh of the whole model then took about 5 seconds. Checks identical before and after: 354,602 rows, 514 Year start lines in 5 entries, FY2023 actual 134,957.98 and budget 43,414.39. Lesson: a row-by-row CALCULATE over the whole table is the classic slow calculated column; restrict it to the rows that need it, or compute it in Power Query.
- **Fix 2:** `Tax_Monthly` now starts with `Src = Table.Buffer ( Journals_Source )` and uses it in all steps, instead of re-reading Journals_Source (the Excel file) for each of its three branches. Result identical (61 accrual lines, same debit and credit totals, same FY2023 figures).
- **Fix 3 (parameter metadata):** the `DataFolder` parameter was created through the modelling connection and lacked the annotations Desktop writes for a parameter (`PBI_ResultType = Text`, `PBI_NavigationStepName = Navigation`). Added them. This breaks our own rule from section 4 (queries created outside Desktop's Power Query editor look unknown to Desktop, hence "pending changes"); if the banner persists, open Transform data once and let Desktop rewrite the parameter.
- **Possible contributor (confirmed in 23.5):** the model files in the OneDrive folder all carried the same modified time (4 Dec 00:13) while `.pbi/cache.abf` was older (3 Dec 17:55). OneDrive touching the files, or the cache being older than the definition, makes Desktop discard the cached data on open ("incomplete or no data"). Test: refresh, save, close and reopen without changing anything; if the banners return, it is the sync/cache and not the model.

### 23.2 Red and green: two tiers (decision by Craig, "two tiers, tweak after seeing it")
- Before: three pairs. Solid #16A34A / #DC2626 (bars, waterfall); light #86EFAC / #FF8F8F (numbers, lollipops on budget_vs_actual); theme #5BD667 / #FF6B76 (sankey bands and nodes, built-in triangle icons on monthly_chart).
- Rule now: **solid areas** = #16A34A / #DC2626 (bars, bridge, sankey bands and nodes). **Thin marks and text** = #86EFAC / #FF8F8F (numbers, lollipops, triangles).
- Changes: sankey spec signals `green`/`red` changed from #5BD667/#FF6B76 to #16A34A/#DC2626; income_statement (waterfall) Deneb marks 10, 13, 14, 15 (the ▲▼ markers and the lollipop stick, circle and arrows) now use `goodText`/`badText` instead of `good`/`bad`; custom theme SoftDark.json `good`/`bad` changed to #86EFAC/#FF8F8F so the matrix triangle icons follow the number colour. `docs/income-waterfall-build.py` and `docs/income-waterfall-vega-spec.json` updated to match. Backup: `docs/backup-2026-12-05-colours-report`.
- budget_vs_actual lollipop and the 12 month numbers were already on the light pair, so unchanged.

### 23.3 Sankey heading
- New measure `Sankey_Title` (folder Sankey) with the same logic and padding as BvA_Title: "Income Statement Flow 2023 - Full year / Mar / YTD to Mar / Mar to May". Tested: Full year, month, YTD.
- sankey page: title textbox narrowed to w345 (same as the other pages), new card `sankey_heading` (Calibri 26, #D0D0D0, x410 y2 w470 h76, no title/background/border).

### 23.4 Two copies of the project: which one Desktop had open (5 Dec 2026)
- My colour and heading edits were written to the OneDrive folder, but Craig's Desktop had the git copy (`C:\github\case-studies\income-statement-trading-company`) open, so he saw none of them and no banner. The model fixes had been made live in that open session and saved into the git copy, so neither copy had everything.
- Resolution: the **git copy is now the working copy** (it is the one linked to GitHub and the one Desktop opens). The five report edits (sankey and waterfall Deneb files, theme, sankey title, new sankey heading) were copied into it, `DataFolder` was set back to the repo path (Desktop had saved the OneDrive path), and the copied files were converted to Windows line endings so git shows only the real changes. OneDrive is refreshed from the git copy afterwards. Lesson: before editing report files, check which folder Desktop has open (the window title does not say; look at where `.pbi/cache.abf` is being updated).

### 23.5 Result of the slow-open fix and what the banners really were
- First open of the git copy after my file edits: both banners and a full slow load. Reason: I changed `expressions.tmdl` (DataFolder) at 19:23, after the cache was written at 19:10, so Desktop discarded the cached data ("incomplete or no data") and reloaded everything from Excel.
- Craig then refreshed, saved, closed and reopened with no changes: **quick open, no banners, no "pending changes"**. So the slow open was the per-row EntryDebit column (fix 1) plus the stale cache, not the model definition itself.
- If it comes back: (1) any edit to model files outside Desktop makes the cache stale, so after such an edit open, refresh, save, close and reopen once; (2) `.pbi/cache.abf` is in `.gitignore`, so the first open after a clone always loads from Excel (about 10 to 15 seconds now, not minutes); (3) if it is slow even with a good cache, re-check for row-by-row CALCULATE columns on `journal_transactions`.
- Desktop also renumbered `tabOrder` on six visuals when it saved (my new heading cards share tab order 1000 with an existing visual). Harmless.

### 23.6 Lollipops now solid red and green (Craig, 5 Dec 2026)
- Craig asked for the budget_vs_actual lollipops to use the same red and green as the sankey and income statement. `PL_Variance_Lollipop` now uses rgb(22,163,74) and rgb(220,38,38) (#16A34A / #DC2626) instead of the light pair. Stem and dot sizes unchanged. This supersedes the last line of 23.2: the budget_vs_actual lollipops are now on the solid tier.
- Still on the light tier: numbers, the matrix triangles, and the lollipop stick and arrows inside the income_statement Deneb waterfall. These now differ from the budget_vs_actual lollipops, so Craig may want a further tweak.

### 23.7 Sankey heading alignment (legacy card, centred text)
- Same issue as on budget_vs_actual (section 21.4): the legacy card can only centre text, so the text start depends on box width and text length. The trailing non-breaking-space padding in `Sankey_Title` keeps the left edge roughly constant as the period text changes.
- The sankey prefix ("Income Statement Flow ") is longer than the budget one, and the box was 470 wide, so the text started about 17 px too far right. Centred text moves by half of any width change, so the box width was reduced from 470 to 436 (2 x 17 = 34). Checked by eye in Desktop; looks aligned with budget_vs_actual.
- Rule of thumb: text too far right by n px, make the box n x 2 narrower; too far left, make it n x 2 wider. Re-check with a short period (Dec) and a long one (12 months).

## 24. Open items and backlog (5 Dec 2026, 20:04) - so nothing slips
Agreed with Craig. Done items are in sections 22 and 23; these are still open.

**This project (trading company)**
- Sankey heading: done (23.3, 23.7).
- Colour tweaks: Craig said he may want more than one pass after seeing the two tiers. Known inconsistency: budget_vs_actual lollipops are solid, the lollipop marks inside the income_statement waterfall are on the light tier (23.6). Decide and align.
- Clean-up pass on the whole project (naming, leftover test measures and bookmarks, docs tidy). Not started.
- Page navigation (buttons or navigator between the four tabs): to look at together. Not started.
- Slow open: fixed and explained in 23.1 and 23.5; re-check after any large model change.
- OneDrive `_to_delete` folder: created by a copy mishap on 5 Dec (23.4); Craig to delete it.
- Load into Fabric (the Fabric trial ends around 31 Dec; reminder set for 23 Dec). Not started.

**Next projects, in order**
1. "Performance Report - Insurance" into the repo (quick fixes to reporting errors, key learnings from the card visuals, keep the light theme, decide smart narrative versus correcting the executive summary text, and check the Bristol Insurance branding and that no client data is included). Craig is doing this next, 5 Dec evening.
2. "Income Statement - Service Company": fresh project in its own folder `income-statement-service-company`, started 6 Dec. Reuse the lessons in `key-learnings.md`, especially the cache and slow-column points (23.1, 23.5).
3. Check whether the rayfin-todo and income-statement-app projects use Rayfin functions or file storage (Pro cannot run those).

