# Key learnings: income statement on an unfamiliar chart of accounts

Companion to `model-build-log.md`, which has the detail. This page is the short version: what we found, what we decided, and what transfers to other projects.

## 1. Does the method carry over?

Yes, with five adaptations. Everything else (account ranges to report lines, subtotals, signed amounts, a date table with fiscal years) worked as in the main 3-way statements model.

| Difference in this data | What we did |
|---|---|
| `Debit` and `Credit` columns instead of a signed amount | `Amount = Credit - Debit`, so revenue is positive, costs negative and subtotals simply add |
| No account names, only numeric IDs | Built the account list from the journals and labelled each "Account <ID>" |
| No flag for year-end journals | Detected them by size and date (see 3 below) |
| Subtotals already exist as ranges in the category table | No subtotal logic needed |
| No budget | Generated one from corrected actuals |

## 2. Data findings worth checking on any extract

- Every account fell inside at least one LOW to HIGH range, so nothing was unclassified. Check this first.
- A line can carry both a debit and a credit, so use Credit minus Debit, never one side alone.
- Duplicate names across groups (for example a product line under both Revenue and Cost of Goods Sold) merge in a visual. Append an invisible character, `UNICHAR(8203)`, to the repeats so they stay distinct.
- Tax was a plug: exactly minus profit before tax, so profit after tax was zero in almost every month. Posting a corrected monthly accrual, and keeping the original available behind a switch, fixed the story without destroying the source.
- Journals stop in early 2025, so the last fiscal year is a stub.

## 3. Year-end closing journals

Each 1 January holds one very large journal that reverses the previous year's P&L. Flagging by date alone would remove real postings, so the rule is "1 January and entry debits of at least 1,000,000". A switch (Exclude or Include) keeps the behaviour visible and reversible. The corrected-tax and year-start switches interact; Include is for inspection only.

## 4. DAX or M

Calculated columns in DAX (such as the year-start flag) are invisible to Power Query. A table built in M from the journals cannot use them without rebuilding them in M. That is the real cost of mixing the two. See `dax-tables-vs-mcode.md` in the full docs.
- A calculated column that does a row-by-row `CALCULATE ( SUM ( ... ), ALLEXCEPT ( ... ) )` over a large table (here 354,602 rows) made every refresh take minutes. Restrict it to the rows that need it (here the 844 lines dated 1 January) or compute it in Power Query. See model-build-log 23.1.

## 5. Deneb (Vega and Vega-Lite) lessons

- Generate the spec with a script and render it offline (vl-convert) with real numbers before touching Desktop. It makes layout problems visible in minutes.
- The dataset is called `dataset` and field names come from the measure display names. The spec is stored as a DAX-style string, so single quotes are doubled.
- A Deneb visual cannot see a matrix's expand state. If a visual needs a view toggle, put it in a slicer-driven field (here a small `Switch_View` table).
- Always remove filters on every column the visual groups by. The annual waterfall used `REMOVEFILTERS` on both Month and Period; missing one made annual figures follow the month slicer.
- Blank is not zero: a month with a budget but no postings must still show a cell.

## 6. Report design tricks

- **Flyout filter panel:** a rail, a filter icon that opens a bookmark, a teal icon that closes it, and a hidden group holding the panel and slicers.
- **Matrix picture column:** a DAX measure returns `data:image/svg+xml;utf8,<svg ...>`, data category Image URL. Use `rgb()` colours (a `#` needs URL encoding). The matrix sizes pictures by its own Image size setting (`imageHeight` and `imageWidth` in the saved file), not by the SVG size.
- **Blank column header:** an empty or whitespace-only display name falls back to the field name. Use a non-whitespace blank such as the Braille blank U+2800.
- **Dynamic heading next to a fixed title:** a legacy card always centres text and has no alignment option. Pad the measure with trailing non-breaking spaces so the heading is the same width whatever the selection.
- Keep numbers as well as pictures. People like the visual to guide the eye but still want the exact figures.
- Legacy card headings only centre text, so alignment depends on box width and text length: if the text starts n px too far right, make the box 2n px narrower. See model-build-log 23.7.

## 7. Working with Claude and the Power BI Modeling MCP

- Model changes made through the MCP live only in the open session until you save. Save, check the title bar time, and only then let anything write report files.
- When report files are edited outside Desktop, click Apply on the "files changed externally" banner. Anything unsaved in Desktop is lost at that point.
- Queries must be created in Desktop's Power Query editor; queries added through the connection are not known to Desktop and can disappear on Apply.
- Take a backup folder before each batch of file edits and check a marker in the file afterwards. A stale copy under a reused file name cost one round of confusion.
- Replace hard-coded file paths with a parameter before sharing a project (here `DataFolder`), and verify with before and after totals.
- PBIP opening tips: Desktop only trusts `.pbi/cache.abf` if the model files have not changed since it was written. Editing model files outside Desktop (or a git checkout) makes it discard the data and show "incomplete or no data" banners; open, refresh, save, close and reopen once. Check which copy of the project Desktop has open before editing files by hand. See model-build-log 23.4 and 23.5.

## 8. Things deliberately left as they are

- Account 623 ("Taxes & Licenses") is used as the tax line. This is a demo choice.
- Tax is a monthly rate, not apportioned by day, so the year of the rate change shows a blended rate.
- The margin is very thin (about 0.7% before tax) because of the source data, not the model.
