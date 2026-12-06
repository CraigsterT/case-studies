# Case studies

A growing collection of small data and analytics projects, mostly built with Power BI, Microsoft Fabric, DAX, SQL and Python. Each project lives in its own folder with its own README, data notes and screenshots.

| Project | What it is | Tools |
|---------|------------|-------|
| [Bristol Quality of Life](bristol-quality-of-life/) | Interactive ward map and ranked table for Bristol City Council's Quality of Life survey. Pick any of 294 questions. | Power BI (PBIP/PBIR), DAX, Deneb (Vega-Lite) |
| [Income Statement - Trading Company](income-statement-trading-company/) | Income statement (P&L) for a fictitious trading company from raw journals: variance waterfall, monthly chart, Sankey and budget vs actual matrix. Tests how well a method carries over to an unfamiliar chart of accounts. | Power BI (PBIP/PBIR), DAX, Power Query, Deneb (Vega, Vega-Lite), SVG |
| [Insurance Performance Report](insurance-performance-report/) | Claims performance for a fictitious insurer across four regions and four years: region KPI cards with prior-year change, drill-through trend pages, tooltips and an executive summary. Built for an interview task, then reviewed and corrected. | Power BI (PBIP/PBIR), DAX, Power Query |

<table>
  <tr>
    <td width="50%"><a href="bristol-quality-of-life/"><img src="bristol-quality-of-life/docs/images/page6_overview.png" alt="Bristol Quality of Life: ward map and ranked table"></a></td>
    <td width="50%"><a href="income-statement-trading-company/"><img src="income-statement-trading-company/docs/images/01-income-statement-annual.png" alt="Income Statement - Trading Company: annual variance waterfall"></a></td>
  </tr>
  <tr>
    <td align="center"><sub>Bristol Quality of Life: ward map and ranked table</sub></td>
    <td align="center"><sub>Income Statement - Trading Company: annual variance waterfall</sub></td>
  </tr>
  <tr>
    <td width="50%"><a href="insurance-performance-report/"><img src="insurance-performance-report/docs/images/01-regional-kpis.png" alt="Insurance Performance Report: regional KPI cards"></a></td>
    <td width="50%"></td>
  </tr>
  <tr>
    <td align="center"><sub>Insurance Performance Report: regional KPI cards</sub></td>
    <td></td>
  </tr>
</table>

## Notes

- Data licences and attributions are listed in each project's README. Source data that cannot be redistributed is not committed; each project explains where to get it.
- Projects are saved in Power BI's text-based PBIP format, so the model and report definitions can be read and compared in Git.
- The MIT licence in this repo covers my own code, report and model definitions. It does not cover third-party data, which stays under its original licence (see each project's README).
- These projects are independent and are not affiliated with or endorsed by Bristol City Council or any data publisher.
