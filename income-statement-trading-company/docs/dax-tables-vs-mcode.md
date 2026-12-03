# DAX tables in this model, compared with the M code (Power Query) in the original model

Written 29 Nov 2026. Audience: Craig, and anyone reading the Financial Reporting in Power BI notes later.

**Status of the code below.** The DAX is copied from the saved model (Income_Statement.SemanticModel TMDL) and runs. The "original" M is copied from financial_statements.SemanticModel. The "M equivalent" blocks are written by Claude to show how the same table would be built in Power Query; they are illustrative and have NOT been run in Desktop, so test each one before relying on it.

---
## 1. Why this model is different (the deviation)

The original model builds almost every table in Power Query (M). This model builds the small and derived tables as DAX calculated tables. Reasons, in the order they mattered:

1. **Tooling.** Claude builds model objects live through the Power BI Modeling MCP. DAX tables, columns, measures and relationships can be created that way and survive. Power Query queries cannot: queries created through the MCP are wiped by the next Apply and must be created in Desktop's Power Query editor (this happened on 26 Nov and is logged in section 4). So the dates tables, the journal sources and the tax queries were built by Craig in Power Query, and everything that could safely be DAX was DAX.
2. **The source data is already in the model.** ChartOfAccounts, BridgeAccounts and Accounts are derived from sage_category, sage_goup and journal_transactions, which are loaded tables. A calculated table can read those directly; the M version would reference them as queries.
3. **Speed of building and testing.** A DAX table can be rebuilt and checked in one step (create, refresh, query).

What it costs is in section 3.

---
## 2. M versus DAX: how each thinks

| | M (Power Query) | DAX calculated table |
|---|---|---|
| Where it runs | In the Power Query engine, during data refresh, before the table is loaded | In the model engine, after the source tables have loaded, as part of model refresh |
| What it reads | Queries, files, databases, parameters | Tables already in the model (and their relationships) |
| Style | A list of named steps, each one a new table made from the step before (let ... in) | One expression that returns a table, built from table functions; VAR holds intermediate tables |
| Row logic | Row by row (each [Column] means this row) | Set-based, with filter context; "row context" only inside iterators such as ADDCOLUMNS, FILTER, SELECTCOLUMNS |
| Joins | Table.NestedJoin / Merge, or a cross join with a constant key | GENERATE / CROSSJOIN, FILTER with a comparison, or relationships |
| Hand-typed data | Enter Data (compressed Table.FromRows) or #table | DATATABLE |
| Visible in | Power Query editor, query groups, the applied steps panel | Model view and Data view only; the expression sits in the table's partition |
| Refresh | Re-runs on refresh of that query; can use query folding | Recalculated every time the model refreshes, from the loaded tables; no folding, uses model memory while calculating |
| Documentation | Step comments (the original model comments every step) | Comments with -- or //; VAR names |

Mental model: **M** says "take this table, then change it, then change it again" (a recipe). **DAX** says "this table is the result of this expression" (a formula). In DAX you build the same recipe out of VARs.

---
## 3. Consequences to be aware of

- **Dependency order.** A calculated table is calculated after the tables it reads. BridgeAccounts reads Accounts and sage_category; ChartOfAccounts reads sage_category and sage_goup; Budget_Facts reads journal_transactions, Dates and BridgeAccounts. Change the journals and the budget (and Sankey) recalculate too.
- **Budget_Facts moves with the data.** It is generated from the (corrected) actuals, so it is always 5% above last year. That is the point here (demo data) but would be wrong for a real budget, which should come from a file (M).
- **A calculated table cannot feed a Power Query step.** If you ever want Accounts in a merge, it has to be built in Power Query first.
- **Edits are in the model, not the query list.** Craig sees these tables in Model view; to read the formula, open the table's Table tools or Tabular Editor (TMDL partition `source =`).
- **MCP changes are live only until saved.** See the build log lessons: save in Desktop before closing, or the change is lost.
- **Portability.** M tables read the same in any model. DAX tables depend on the table and column names in this model (sage_category[LOW] and so on).

---
## 4. Table by table

Summary first, detail below.

| Table | Here | Original model | Who builds it |
|---|---|---|---|
| journal_transactions | M (Excel chain) + append of Journals_TaxCharge, with DAX columns Amount, EntryDebit, JournalType, TaxLine | Journals (M: AUDIT_JOURNAL + Journals_Update + opening balances + tax charge + tax payments, sorted) | Craig, Power Query |
| sage_category, sage_goup | M | not used (the original has Excel class tables XL_AccountClasses and CoA_* instead) | Craig |
| Accounts | **DAX** | M (NOMINAL_LEDGER cross-joined to XL_AccountClasses) | Claude, MCP |
| BridgeAccounts | **DAX** | M (BridgeAccounts_numerator + custom parts appended) | Claude |
| ChartOfAccounts | **DAX** (+ DAX column DisplayMultiplier) | M (ChartOfAccounts_interim + CoA_BlankRows + CoA_Custom) | Claude |
| Budget_Facts | **DAX** (generated from actuals) | M (unpivot of the Budget FY sheets in an Excel workbook) | Claude |
| Dates, DatesSlicers | M | M | Craig |
| Tax_Rates, Tax_Monthly, Journals_TaxCharge, Journals_Source | M (helper queries, load off) | Journals_TaxCharge in M | Craig |
| Switch_Period, Switch_Tax, Switch_YearStart, Switch_Metric | **DAX** (DATATABLE) | Switch_Period: M (Enter Data) | Claude |
| Bridge_Steps, Sankey_Flows | **DAX** | no equivalent (new here) | Claude |
| _Measures | **DAX** (ROW placeholder) | income_statement_measures (M placeholder table) | Claude |

### 4.1 Accounts

**DAX (this model):**
```dax
ADDCOLUMNS (
    DISTINCT ( SELECTCOLUMNS ( journal_transactions, "AccountID", journal_transactions[AccountID] ) ),
    "Account", "Account " & [AccountID]
)
```
Reading it: SELECTCOLUMNS cuts the journals down to one column; DISTINCT keeps each account once; ADDCOLUMNS adds a text name, "Account 754". This data has no account names, so the name is made up from the number.

**Original (M)** works from a full nominal ledger and attaches a class to each account:
1. NOMINAL_LEDGER is the list of accounts.
2. A constant column MergeIndex = 1 is added so every account can be joined to every class range (a cross join).
3. XL_AccountClasses is merged on that constant and expanded (AccountClass, MinAccountRef, MaxAccountRef, Report, DisplayMultiplier, PctMultiplier).
4. KeepRow = account is between the min and max of the range; only rows where it is true are kept, so each account lands in one class.
5. The helper columns are removed; Accounts_duplicateNames is merged on ACCOUNT_REF to fetch an extended name where two accounts share a name; AccountName = the extended name if there is one, otherwise NAME.

**M equivalent of the DAX version (illustrative, not run):**
```m
let
    Source = journal_transactions,
    Ids = Table.Distinct(Table.SelectColumns(Source, {"AccountID"})),
    Named = Table.AddColumn(Ids, "Account", each "Account " & Text.From([AccountID]), type text)
in
    Named
```
Same idea: pick the column, remove duplicates, add a text column. Difference: in M a step is named and can be inspected; in DAX the result is the whole expression.

### 4.2 BridgeAccounts

The bridge says which accounts belong to which chart line (LineID), so a line can be summed without a join per line.

**DAX (this model):**
```dax
VAR Multi =
    FILTER (
        SUMMARIZE ( sage_category, sage_category[CHART], sage_category[CATEGORY] ),
        CALCULATE ( DISTINCTCOUNT ( sage_category[NAME] ) ) > 1
    )
VAR Hits =
    GENERATE (
        sage_category,
        FILTER ( Accounts, Accounts[AccountID] >= sage_category[LOW] && Accounts[AccountID] <= sage_category[HIGH] )
    )
VAR GroupRows =
    SELECTCOLUMNS ( Hits, "LineID", sage_category[CHART] & "-" & sage_category[CATEGORY], "AccountID", Accounts[AccountID] )
VAR DetailRows =
    SELECTCOLUMNS (
        FILTER ( Hits, sage_category[CATEGORY] IN SELECTCOLUMNS ( Multi, "c", sage_category[CATEGORY] ) ),
        "LineID", sage_category[CHART] & "-" & sage_category[CATEGORY] & "-" & sage_category[SORT_ORDER],
        "AccountID", Accounts[AccountID]
    )
RETURN
    DISTINCT ( UNION ( GroupRows, DetailRows ) )
```
Reading it:
- `Multi` = the categories that have more than one NAME in sage_category (so they have detail lines). CALCULATE(DISTINCTCOUNT) inside FILTER over SUMMARIZE is the standard "count within each group" pattern (context transition: each row of the summary becomes a filter).
- `Hits` = for every row of sage_category, the accounts whose number falls between LOW and HIGH. GENERATE runs the inner table once per outer row (like a cross join with a condition).
- `GroupRows` = one bridge row per (category, account) at the group level.
- `DetailRows` = the same but only for categories in Multi, with the SORT_ORDER added to the LineID so each detail line has its own id.
- UNION stacks them and DISTINCT removes repeats.

**Original (M):** BridgeAccounts = Table.Combine of BridgeAccounts_numerator (the category ranges) plus four appended parts for the custom lines (grouprefs and generic ranges, numerators and denominators). The custom parts exist because the original has ratio lines and Gross Profit style custom lines.

**M equivalent of the DAX version (illustrative, not run):**
```m
let
    Accts = Accounts,   // a query, see 4.1
    Cat = sage_category,
    Hits = Table.AddColumn(Cat, "Hit", (c) => Table.SelectRows(Accts, (a) => a[AccountID] >= c[LOW] and a[AccountID] <= c[HIGH])),
    Expanded = Table.ExpandTableColumn(Hits, "Hit", {"AccountID"}),
    GroupRows = Table.AddColumn(Expanded, "LineID", each Text.From([CHART]) & "-" & Text.From([CATEGORY]), type text),
    // detail rows need the list of categories with more than one NAME: group, count, filter, then repeat with SORT_ORDER
    Combined = GroupRows,  // plus the detail rows via Table.Combine
    Result = Table.Distinct(Combined)
in
    Result
```
(The detail half is left as a sketch: it needs a Table.Group on CHART and CATEGORY with a distinct count of NAME, then a join back.) This is where M is longer than DAX: a condition join needs a nested-table column and an expand, where DAX has GENERATE and FILTER.

### 4.3 ChartOfAccounts

The list of report lines, with Group rows and Detail rows, an order, and a Level.

**DAX (this model):** built from three VARs:
- `Groups` = one row per category from sage_goup: LineID "CHART-CATEGORY", Line = TITLE, Kind "Group", LineOrder = CATEGORY x 100 + 99 (so the group total line sorts after its details).
- `DetailBase` = one row per NAME/SORT_ORDER for the categories in Multi, with "Sales - " and "COGS - " removed from the name; LineOrder = CATEGORY x 100 + SORT_ORDER.
- `DetailUnique` = makes duplicate names unique: a name repeated in a later group gets one invisible zero-width space (UNICHAR(8203)) per earlier group with the same name, using REPT and EARLIER to count them. This is why COGS lines look the same as the revenue lines but are different values; the Sankey and the matrix depend on it, and Deneb strips it for display.
- The result UNIONs Groups and Details and adds Group (LOOKUPVALUE of the title) and Level (1 for Group, 2 for Detail).

A calculated column DisplayMultiplier = IF(CategoryID IN {3,7,10,13,16}, -1, 1) shows costs as positive numbers.

**Original (M):** ChartOfAccounts_interim (the lines from the accounting system with group details) + CoA_BlankRows (spacer rows) + CoA_Custom (custom lines such as Gross Profit) combined with Table.Combine. Order, blank rows and custom lines are hand-listed in Excel and loaded.

**Difference to note:** the original lists every line by hand (full control, extra upkeep); this model derives them from sage_category, so a new category appears without anyone typing it, but the blank spacer rows and custom subtotals are not in the table (the matrix does them with the Group rows and blank-rows setting).

### 4.4 Budget_Facts

**DAX (this model):**
```dax
VAR Growth = 0.05
VAR FirstBudgetYear = 2022
VAR LastBudgetYear = 2024
VAR PLAccounts = DISTINCT ( BridgeAccounts[AccountID] )
VAR Src =
    FILTER (
        journal_transactions,
        journal_transactions[JournalType] = "Normal"
            && journal_transactions[TaxLine] <> "Original tax"
            && journal_transactions[AccountID] IN PLAccounts
    )
VAR Base =
    ADDCOLUMNS (
        SUMMARIZE ( Src, journal_transactions[AccountID], Dates[CalendarYear], Dates[Period] ),
        "PriorMonthEnd", CALCULATE ( MAX ( Dates[Date] ) ),
        "Amt", CALCULATE ( SUM ( journal_transactions[Amount] ), journal_transactions[JournalType] = "Normal", journal_transactions[TaxLine] <> "Original tax" )
    )
RETURN
SELECTCOLUMNS (
    FILTER ( ADDCOLUMNS ( Base, "BudgetDate", EOMONTH ( [PriorMonthEnd], 12 ) ),
             YEAR ( [BudgetDate] ) >= FirstBudgetYear && YEAR ( [BudgetDate] ) <= LastBudgetYear && [Amt] <> 0 ),
    "Version", "Budget", "Date", [BudgetDate], "AccountID", journal_transactions[AccountID],
    "Amount", ROUND ( [Amt] * ( 1 + Growth ), 2 ), "OriginalAmount", [Amt] )
```
Reading it: keep normal journals on P&L accounts (with the corrected tax); group by account, year and month; for each group CALCULATE takes the month's last date and the month's total (the group becomes a filter: context transition); shift the date forward 12 months with EOMONTH; keep FY2022 to FY2024; multiply by 1.05. The three VARs at the top are the "parameters".

**Original (M):** reads the Excel workbook ReportMetadata.xlsx, takes every sheet named "Budget FY..", derives FY from the sheet name, promotes headers, appends the sheets, selects the columns, UNPIVOTs the Period1 to Period12 columns into rows, converts the period number, trims NominalCode, builds Date = end of month with Date.EndOfMonth(Date.AddMonths(#date(FY-1, YearEndMonth, 1), Period)), signs the amount (accounts under 5000 are income, so -1), adds Version "Budget", and keeps the final columns. A real budget typed by someone, one sheet per year.

**M equivalent of the DAX version (illustrative, not run):** group the journals and shift the date.
```m
let
    Src = Table.SelectRows(journal_transactions, each [JournalType] = "Normal" and [TaxLine] <> "Original tax"),   // JournalType and TaxLine are DAX columns here, so in M they would have to be rebuilt first
    WithMonth = Table.AddColumn(Src, "MonthEnd", each Date.EndOfMonth([Transaction Date]), type date),
    Grouped = Table.Group(WithMonth, {"AccountID", "MonthEnd"}, {{"Amt", each List.Sum([Amount]), type number}}),
    Shifted = Table.AddColumn(Grouped, "Date", each Date.EndOfMonth(Date.AddMonths([MonthEnd], 12)), type date),
    InRange = Table.SelectRows(Shifted, each Date.Year([Date]) >= 2022 and Date.Year([Date]) <= 2024),
    Budget = Table.AddColumn(InRange, "Amount", each Number.Round([Amt] * 1.05, 2), type number)
in
    Budget
```
Why this one is awkward in M: Amount, JournalType and TaxLine are DAX calculated columns on journal_transactions, so Power Query cannot see them. That is the biggest practical limit of mixing the two: DAX columns are not available to M. (In the original model, the equivalent columns are made in M.)

### 4.5 Switch and helper tables (DATATABLE)

**DAX:** `DATATABLE("Option", STRING, "Sort", INTEGER, {{"Corrected", 1}, {"Original", 2}})`. Typed in the formula; no source.

**Original (M):** Switch_Period is Enter Data, which stores the rows as compressed JSON and rebuilds them with `Table.FromRows(Json.Document(Binary.Decompress(...)))`. Same result, but unreadable in a diff.

**M equivalent (illustrative):**
```m
#table(type table [Option = text, Sort = Int64.Type], {{"Corrected", 1}, {"Original", 2}})
```
`#table` is the readable M version, and is usually better than Enter Data in a version-controlled project because the rows show in the file.

DATATABLE tables here: Switch_Period, Switch_Tax, Switch_YearStart, Switch_Metric, Bridge_Steps. Sorting: Option/Metric/Step is set to sort by the Sort column (column property, not code).

### 4.6 Sankey_Flows

DATATABLE gives the ten fixed chain rows (Source, Target, levels, which group and sign give the value); a SELECTCOLUMNS over ChartOfAccounts gives one row per Revenue, COGS, Operating Expenses and D&A line; UNION stacks them. In M: `#table(...)` for the chain, `Table.SelectRows` and `Table.AddColumn` over ChartOfAccounts for the lines, `Table.Combine` to stack. Same three parts.

### 4.7 DAX calculated columns on journal_transactions (not tables)

| Column | DAX | Original |
|---|---|---|
| Amount | Credit - Debit | not checked against the original Journals query |
| EntryDebit | CALCULATE(SUM(Debit), ALLEXCEPT(table, JournalEntryID)) = the total debit of the whole journal | no equivalent found |
| JournalType | "Year start" if 1 January and EntryDebit >= 1,000,000, else "Normal" | the original appends an opening-balances query dated MinDate - 1 (a different way of handling the same problem) |
| TaxLine | "Original tax" / "Tax accrual" / "Other" from the account and JournalEntryID | the original appends Journals_TaxCharge (and Journals_TaxPayments) in its Journals query |

These could be M columns (Table.AddColumn). They are DAX because they were added through the MCP and depend on whole-journal totals, which is simple in DAX (ALLEXCEPT) and needs a Table.Group plus a join in M. Cost: DAX columns are stored in the model and calculated at refresh; they cannot be used in Power Query steps.

---
## 5. What I'd move to M, and what to leave

- **Leave in DAX:** the switch tables and Bridge_Steps (tiny, typed, DATATABLE is fine), Sankey_Flows (derived from ChartOfAccounts), _Measures.
- **Consider moving to M if this becomes more than a case study:** Accounts, BridgeAccounts, ChartOfAccounts (they define the report structure, and the original model keeps them in M so they can be inspected as steps and shared with other tables), and the calculated columns on journal_transactions (so M steps can use them).
- **Keep as DAX on purpose:** Budget_Facts here, because it is generated from the actuals. A real budget should be an M table from a file.
- **Rule of thumb:** M for shaping data that comes from outside the model (files, databases) and anything other queries need; DAX for tables that are defined by the model's own tables and measures.
