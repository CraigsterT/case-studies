# Review and fixes (December 2026)

Two years after building this report I went back over it, checking the figures on the report against the model. This log records what was found, what changed, how, and why, so the lessons can be reused.

## Fixed

| # | Where | Problem | Fix | How it was found |
|---|-------|---------|-----|------------------|
| 1 | Performance page, West card | The card was filtered to South and West together, so 2022 showed 113 claims instead of 65 | Corrected the visual's Region filter | Compared each card with a DAX query by region and year |
| 2 | `KPI[△ Open]` measure | Divided the change by the current year's open claims instead of the prior year's, so North 2022 showed 20.0% instead of 16.7% | Changed the denominator to the prior-year value | Re-derived one card by hand (30 open in 2021, 25 in 2022) |
| 3 | Executive Summary text | Said East's ratio was 0.42 (it is 0.41); said Family was the weakest product (Motor is lower, 0.41 against 0.42); said the ratio "remained steady" at 0.43 (it ranged from 0.38 to 0.47 by year); called the 2022 peak a "surge"; guessed at causes the data cannot show | Rewrote the commentary with figures taken from the model; removed claims about causes | Queried the profitability ratio by region, product and year |

## Left as it is, for now

- The `△` measures use `ABS`, so a fall and a rise show the same number and only the colour shows direction. An arrow or sign would be clearer.
- "Avg Days Open" is the average working days to close, for closed claims only. A better label would say that.
- `△ Days` is prior year minus current year, so a positive figure means claims closed faster.
- The cards hold five measures but show three without scrolling.
- The measure `Profitbaility Ratio` has a spelling slip in its name.
- Motor has no 2023 claims and Cyber none in 2020, so some product comparisons have gaps.

## Lessons

- Check every card's total against a table of the same figures. That would have caught the West filter.
- Write commentary from queried figures, not from reading the charts.
- Decide what "no change" looks like and apply it to every measure.
- Keep direction (arrow or sign) separate from judgement (colour).
