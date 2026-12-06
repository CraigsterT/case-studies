# Insurance Performance Report

A claims performance report for a fictitious insurer, **Bristol Insurance**. It compares four regions (North, South, East, West) across 2020 to 2023: claims, average cost, days to close and profitability, with drill-through pages for each region and an executive summary.

I built it in December 2024 as a second-stage interview task. I was given a claims dataset and no brief beyond "build a report", and had five days to build it while preparing for the interview. I worked from YouTube videos and documentation, with no MCP servers or coding assistants. The only AI help was Copilot drafting the first version of the executive summary text from a snip of the page (since corrected, see below). The employer's logo has been replaced with a fictitious one, and I confirmed with the line manager that the report could be shared as a demonstration of my work.

In December 2026 I reviewed it, fixed the reporting errors I found, and documented them in [docs/review-and-fixes.md](docs/review-and-fixes.md).

![Regional performance KPIs](docs/images/01-regional-kpis.png)

## Pages

| Page | What it shows |
|------|---------------|
| Landing Page | Title and an Enter button |
| Performance | One KPI card per region with change against the prior year, with a year slicer and drill-through to each region |
| North, South, East, West | Profit ratio heatmap by month and year, top 3 business partners, cost trends by product, monthly premium vs net amount, cost by business channel |
| Ribbon, Line and Matrix tooltips | Report-page tooltips that appear on hover |
| Executive Summary | Claims and profitability by year and region, claims by year, and written commentary |

| | |
|---|---|
| ![South](docs/images/03-south-regional-trends.png) | ![East](docs/images/02-east-regional-trends.png) |
| ![Tooltip](docs/images/04-south-claim-status-tooltip.png) | ![North](docs/images/05-north-trend-tooltip.png) |

![Executive summary](docs/images/06-executive-summary.png)

## Model

941 claims opened between January 2020 and December 2023. A single `Claims` fact table relates to `Date`, `Region`, `Product`, `Claim_Status`, `Origin` and `Business Partner`.

| Measure | Definition |
|---------|------------|
| Claims | Count of claim rows |
| Avg Cost | Average of total cost to date per claim |
| Days | Average working days (Monday to Friday) from open to closure, for closed claims only |
| Open Claims | Claims with status Open |
| Declined Claims | Claims with status Declined or Non-Policy Closure (shown as "Rejected" on the report) |
| Profitability | Premium minus net amount |
| Profitability Ratio | Profitability divided by premium |
| Change measures (`△ ...`) | Change against the same period one year earlier |
| Colour measures (`cf...`) | Return a hex colour for each card, red or green by direction |

## The KPI cards

The part I like most is the region cards. Each shows a value, its change on the prior year, and a colour for whether that change is good or bad, all driven by measures. The layered shapes behind them were drawn in Microsoft Access and used as a page wallpaper.

## Data

The source data was supplied for the interview task and is **not included** in this repo. The model reads an Excel file through a `Sample_Data` query, and the path in `definition/expressions.tmdl` is a placeholder (`C:\path\to\Sample_Dataset.xlsx`). The model has no data cached, so visuals stay empty until you point it at your own claims data with the same columns (Open Date, Closure Date, Claim Status, Product Type, Region, Origin, Business Partner, Premium Amount, Net Amount, Total Cost to Date and so on).

## Tools

Power BI (PBIP/PBIR format), DAX, Power Query, report-page tooltips, conditional formatting by measure.
