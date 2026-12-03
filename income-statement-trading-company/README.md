# Income Statement - Trading Company

A Power BI project (PBIP format) that builds a full income statement (P&L only) for a fictitious trading company, "Bristol Traders", from a plain journal extract. The aim is to test whether an income statement method developed on one chart of accounts carries over to an unfamiliar one, and to record what had to change.

All figures are demo data. Nothing here relates to a real business.

## What is in the report

All screenshots show fiscal year 2023. Every page has a flyout filter panel (the funnel icon on the left) that is closed here.

### income_statement: variance waterfall

Group-level income statement. Actual and Budget in millions or thousands, the variance to budget as a bar that runs from Revenue down to Profit After Tax, and a lollipop for variance %. Green is favourable and red is adverse, whichever way the number moves. The variance steps tie exactly to the Profit After Tax variance.

![Annual view](docs/images/01-income-statement-annual.png)

A toggle switches to a 12 month view: the full unrounded monthly actuals, coloured green or red by whether that month beat budget.

![12 month view](docs/images/02-income-statement-12-months.png)

### monthly_chart: month by month against budget and last year

A matrix with Actual, Budget and variance with arrows, a selected metric by month against the prior year (hatched), the variance to prior year above it, and a profit after tax bridge from actual to budget.

![Monthly chart](docs/images/03-monthly-chart.png)

### sankey: where revenue goes

Revenue flows through cost of goods sold, gross profit, operating expenses and on to profit after tax. Band width is the actual, labels show the actual and the variance to budget.

![Sankey](docs/images/04-sankey.png)

### budget_vs_actual: the numbers with a visual guide

A matrix that keeps Variance and Variance % as plain numbers (finance people like exact figures) and adds a lollipop column to guide the eye. The lollipop is a DAX measure that returns an SVG picture.

![Budget vs actual](docs/images/05-budget-vs-actual.png)

## Method in one paragraph

Journals (debit and credit lines) are mapped to report lines through account ranges in `sage_category`. Subtotals such as Gross Profits and EBITDA are ranges, not custom logic. Year-end closing journals posted on 1 January are flagged and excluded by a switch. The demo data plugs tax at 100% of profit before tax, so a corrected tax accrual (UK rate by month) can be switched on or off. Budget is generated from corrected actuals so there is something to compare against.

## How to open it

1. Clone the repo and open `income-statement-trading-company.pbip` in Power BI Desktop (PBIP and PBIR preview features enabled).
2. In Home > Transform data > **Edit parameters**, set `DataFolder` to the folder that holds `Accounts.xlsx`, ending with a backslash, for example `C:\github\case-studies\income-statement-trading-company\`.
3. Refresh.

The Deneb visuals need the Deneb custom visual (it is in AppSource).

## Folder contents

- `income-statement-trading-company.pbip`, `.Report`, `.SemanticModel`: the project
- `Accounts.xlsx`: the demo journals and chart of accounts
- `docs/key-learnings.md`: findings and lessons from the build
- `docs/model-build-log.md`: the full step-by-step build log (what, how and why, including deviations)
- `docs/*.json`, `docs/income-waterfall-build.py`: Deneb specs and the script that generates the waterfall spec

## Planned updates

- A heading on the sankey page that shows the current selection, like the other pages.
- Page navigation between the tabs.
- A second project for a service company, in its own folder in the repo.

## Licence

MIT, see the repo root.
