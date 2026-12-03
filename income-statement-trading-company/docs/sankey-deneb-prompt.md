# Prompt for Claude Code: Sankey income statement in Deneb

Project: C:\...\Income Statement\Income_Statement.pbip (Power BI PBIP/PBIR). Close Power BI Desktop before editing report files, reopen afterwards. Do not change the semantic model; it is ready (table Sankey_Flows, measures in _Measures folder "Sankey"). Read docs/model-build-log.md sections 5, 11 and 12 first. Document everything you do in a new section 13 of that log (what, how, why, any deviation).

Task: add a new report page "sankey" with a Deneb visual (Vega, not Vega-Lite) drawing the income statement as a Sankey, actual with budget comparison.

Fields for the Deneb dataset: Sankey_Flows[Source], Sankey_Flows[Target], Sankey_Flows[SourceLevel], Sankey_Flows[TargetLevel], measures Sankey_Actual, Sankey_Budget, Sankey_Variance. Rows with blank Actual are not returned (by design).

Layout rules:
- Columns = levels 0 to 6 left to right. Node name = Source or Target; one node per unique name. Strip U+200B from labels but keep it in the node key.
- Node value = the larger of total inflow and total outflow (inflows can be short because negative lines are dropped; this is intended, show it as a learning point, e.g. a small hatched or grey "unallocated" stub is optional).
- Stack nodes in each column, sorted by value descending with a small gap; node height proportional to value with one common scale across the whole chart.
- Links drawn as cubic Bezier bands from the source node to the target node, thickness = Sankey_Actual, stacked within each node so links do not overlap.
- Colour: green for Revenue, Gross Profits, EBITDA, Profit Before Interest and Tax, Profit Before Tax, Profit After Tax and revenue lines; red/orange for costs (COGS and its lines, Operating Expenses and lines, D&A and lines, Interest, Tax). Must work in dark theme (page background is dark grey). Links at about 35% opacity.
- Labels: node name plus actual value in thousands/millions (format 1.2m, 345k) and variance vs budget with an up/down triangle and percent, e.g. "+4.6% vs budget" (Variance / Budget; skip when Budget is blank).
- Tooltip on links and nodes: Source > Target, Actual, Budget, Variance, Variance %, in full numbers with thousands separators.
- Hover highlights the selected link/node path and fades the rest.

Page set-up: copy the slicers from page budget_vs_actual (FiscalYear, Period, MonthYear/Month, Tax, Year start). The Sankey is only valid for full years or YTD, so default Period to YTD and fiscal year 2023.

Verify: for FY2023 YTD the chain should balance exactly (Revenue = COGS + Gross Profits; Gross Profits = Operating Expenses + EBITDA; EBITDA = D&A + PBIT; PBIT = Interest + PBT; PBT = Tax + PAT). Check the numbers against the matrix on budget_vs_actual. Take a screenshot of the finished page.
