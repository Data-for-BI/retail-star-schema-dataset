# Shifting the dates in this kit

This kit ships with fixed calendar dates. If you want the data to feel current,
or to end on a date you choose, the scripts in `scripts/` move every date in
the kit together, so joins, durations and orderings are preserved. Run them
from the folder that holds the data files (the folder you unzipped).

## Python (recommended)

Requires Python 3.10 or later and polars (`pip install polars`):

    python scripts/shift-dates.py --end-date 2027-12-31
    python scripts/shift-dates.py --end-date 2027-12-31 --nearest-week
    python scripts/shift-dates.py --end-date 2027-12-31 --exact
    python scripts/shift-dates.py --days 364 --dry-run

## SQL (DuckDB)

Install the DuckDB command line tool first (https://duckdb.org/docs/installation,
a single program to download). Open `scripts/shift-dates.sql`, set `end_date` or
`shift_days` at the top, then run:

    duckdb -c ".read scripts/shift-dates.sql"

It moves the dates the same way as the Python script, and also rounds
`end_date` to whole 52-week years unless you set `nearest_week_end_date`
(whole weeks) or `exact_end_date` to true.

## What moves, and how

- Every daily date and timestamp moves by the same number of days, so durations, orderings and joins stay as they were. A day shift in multiples of 7 (such as 364) also keeps weekdays, so weekday and weekend patterns stay put.
- `--end-date` moves the data window so that it ends near the date you give. It moves every date by the whole number of 52-week years (364 days each) that lands nearest that date, so every date keeps its weekday: a Friday stays a Friday. Most holiday peaks stay on their holiday too, but not all of them, because no single shift can keep every holiday in place. A 52-week year is a day or two shorter than a calendar year, so a holiday set as the nth or last weekday of its month (Memorial Day, Labor Day, Martin Luther King Jr. Day) can land a week away from the days that were shipped as it, and a fixed-date holiday such as Christmas Day moves a day or two. After every shift both scripts list each holiday, and each named event planned around one, that moved off its holiday, and by how many days. The window can end up to half a year from the date you give, and the script prints the end date it lands on. `--nearest-week` lands within 3 days of the date instead and keeps weekdays, but a shift that is not a whole number of 52-week years moves every seasonal peak and named event the same number of weeks further from its holiday (a holiday sale that ends weeks before the holiday it is named for). The shipped window ends on 2025-12-31 (the last `fact_order.order_date`). For example, `--end-date 2027-12-31` moves every date by 728 days (two 52-week years), so the window ends on 2027-12-29, 2 days before the date given. After that shift the rebuilt calendar puts these holidays on other days than the days that were shipped as them: Martin Luther King Jr. Day 2024 (7 days later), Labor Day 2024 and 2025 (7 days later) and Memorial Day 2025 (7 days later). So "Labor Day Sale 2026", "Memorial Day Sale 2027" and "Labor Day Sale 2027" no longer sit on the holidays they were planned around. The scripts list these after every shift. `--exact` moves them by 730 days and ends on 2027-12-31 itself, but then every date falls on another weekday. Dates that run past the window (`fact_order_line.promised_date`, `fact_delivery.promised_date` and `dim_product.planned_discontinued_date` and a few more) move by the same number of days.
- A shift that is not a whole number of years leaves partial periods at the edges of the window, and totals by year or month there cover only part of the period. After the example above, 2025 holds 3 days of data, from 2025-12-29; December 2025 holds 3 of its 31 days; December 2027 holds 29 of its 31 days; 2027 holds 363 days of data, to 2027-12-29. The script prints these partial periods after every shift.
- The calendar table (`dim_date`) is rebuilt rather than just shifted: every derived field (keys, labels, fiscal periods, holiday flags) is recomputed from the shifted dates. It is rebuilt as whole calendar years around the shifted dates, so a year slicer never shows a year with only a few days of the calendar in it, and every fact date still finds its day. A calendar column that holds another table's text is looked up from that table as the same run shifts it, so the two always match: `dim_date.phase_event_label` from `dim_promotion.promotion_name` through `phase_promotion_id`.
- Monthly columns stay on the first (or last) day of their month. `fact_order_line.sales_month` is re-derived from the shifted daily date in the same row, so it always agrees with that date. `dim_store.comp_start_date`, `fact_inventory_monthly.snapshot_month` and `fact_sales_plan_monthly.plan_month` move by whole months: the month shift plus the day shift rounded to the nearest month (364 days is 12 months). A day shift is not a whole number of months, so after it a day or two at the edge of each month fall into the next or previous month. The monthly totals stored in the kit keep their shipped sums; see below.
- Year columns move by the shift's whole years (364 days is one year): `dim_channel.launch_year` and `dim_supplier.vendor_since_year`. A day shift is rarely a whole number of years, so a date within a day or two of New Year can land in the neighbouring year while the year columns move by whole years.
- Names and codes that carry the year of their own date (such as a promotion called "Spring Sale 2024" with the code "SPR24") move their year by the same whole years as the year columns, so a name and its code still agree and two yearly events never end up with the same name: `dim_promotion.promotion_name` and `dim_promotion.promotion_code`.

## Columns kept exactly as shipped

Both scripts leave these columns untouched. After a shift they still hold the values the kit shipped with.

These monthly totals were summed from the daily rows on the shipped calendar. Rebuilt from the daily rows, they match on the shipped dates and after a `--months` shift that the script accepts. After a day shift, including every `--end-date` shift, a day or two at each month edge falls into the next or previous month while the stored totals keep the shipped months, so the two differ a little in every month. Measure the daily facts against each other, or recompute the monthly figures from the daily rows, if you need them to tie out:

- `fact_inventory_monthly.units_shipped`
- `fact_inventory_monthly.units_returned_to_stock`
- `fact_inventory_monthly.units_backordered`
- `fact_inventory_monthly.units_received_for_backorders`
- `fact_inventory_monthly.safety_stock_units`
- `fact_inventory_monthly.supplier_shortfall_flag`
- `fact_inventory_monthly.beginning_on_hand_units`
- `fact_inventory_monthly.receipt_units`
- `fact_inventory_monthly.units_liquidated`
- `fact_inventory_monthly.ending_on_hand_units`
- `fact_inventory_monthly.units_allocated`
- `fact_inventory_monthly.available_units`
- `fact_inventory_monthly.ending_inventory_cost`
- `fact_inventory_monthly.forecast_next_month_units`
- `fact_inventory_monthly.weeks_of_supply`
- `fact_inventory_monthly.stock_position`
- `fact_inventory_monthly.stock_position_sort`
- `fact_sales_plan_monthly.showroom_sales_amount`
- `fact_sales_plan_monthly.remote_sales_amount`
- `fact_sales_plan_monthly.actual_sales_amount`
- `fact_sales_plan_monthly.prior_year_sales_amount`
- `fact_sales_plan_monthly.plan_sales_amount`
- `fact_sales_plan_monthly.variance_amount`
- `fact_sales_plan_monthly.variance_pct`


## Columns that tie a month to a daily date

These columns tie a month to a daily date: a month column that moves by whole months, and a daily date (in the same table or looked up from another one) that moves by days. A value that changes in the month of a daily date, a flag for the month a daily date falls in, or a start month built from a daily date are examples. They follow their rule exactly on the shipped dates and after a `--months` shift that the script accepts. A day shift, including every `--end-date` shift, is never a whole number of months, so a daily date within a few days of a month start crosses into the neighbouring month while the months move by whole months. On those few rows the column no longer follows its rule. Recompute the column from the shifted dates if you need every row exact:

- `dim_store.comp_start_date`
- `fact_inventory_monthly.unit_cost`
- `fact_inventory_monthly.launch_month_flag`
- `fact_inventory_monthly.clearance_flag`
- `fact_inventory_monthly.target_cover_weeks`
- `fact_sales_plan_monthly.partial_month_flag`
- `fact_sales_plan_monthly.comp_store_flag`
- `fact_sales_plan_monthly.trading_days`

## Good to know

- A month shift (`--months`) does not suit this kit: its dates include days such as 29 February that a whole-year month shift would merge into one. Use `--end-date` or `--days`. Every month shift is checked first, and one that would merge two real dates is refused before any file changes.
- A shift that is not a whole number of weeks (`--exact`, a `--days` value
  that is not a multiple of 7, or any `--months` shift) moves every date to
  another weekday. Weekday patterns then leave their usual days: the busiest
  day of the week changes and Black Friday falls on another day. The script
  warns before it does this.
- A shift in whole 52-week years (364 days, 728 days and so on, which is
  what `--end-date` does by default) keeps most seasonal peaks and named
  events on their holiday, but no single shift keeps them all. A 52-week year
  is a day or two shorter than a calendar year, so each one moves the dates a
  day or two earlier in the calendar. Thanksgiving and Black Friday usually
  stay put, but a holiday set as the nth or last Monday of its month
  (Memorial Day, Labor Day, Martin Luther King Jr. Day, Presidents Day) lands
  a week away from the days shipped as it whenever that drift crosses into
  another week. Any other shift (`--nearest-week`, `--exact`, a `--days`
  value that is not a multiple of 364, or a `--months` shift) moves them
  further from the holidays in the rebuilt calendar. After every shift both
  scripts list each holiday, and each named event planned around one (such
  as a holiday sale), that moved off its holiday, and by how many days.
- A shift that keeps weekdays moves fixed-date closures such as Christmas
  Day off their date, so after the shift a few rows sit on the new closed day.
- The scripts measure from the shipped dates. If the files were shifted
  already, `--days` and `--months` stop and say so (pass `--again` to shift
  further; in SQL set `allow_reshift` to true). `--end-date` measures from the
  dates the files hold now.
- Both scripts build every shifted table before they replace any file, so a
  refused shift or a table that fails changes nothing. The Python script also
  survives a stop at any point (Ctrl-C, a closed terminal): before its swap
  starts nothing has changed, and if it stops during the swap, its next run
  finishes the swap first. It needs free disk space for one more copy of the
  data while it works.
- Before they change anything, both scripts check that every table sits at
  the same offset from the shipped dates. A folder that holds a mix (files
  copied in from another download, or a shift by an older copy of the script
  that stopped part way) is refused with the tables named, so restore those
  files first.
- The Python script shifts exactly one folder of data per run: the folder
  that holds `scripts/`, or the folder you run it from when the script sits
  elsewhere. If more than one of those holds kit files (a working copy next
  to the download, for example), it stops without changing anything and asks
  you to name the folder with `--data`, so a copy never rewrites the original.
- Files are rewritten in place. Use `--backup` (Python), or keep the original
  download, if you want to return to the shipped dates. `--backup` copies
  every data file, the tables the shift leaves alone included, into a folder
  beside the data folder, named after it with `-pre-shift-backup` added, and
  never inside it, so a tool that reads every file in the data folder (a
  Power BI Folder source, for example) never sees two copies. The backup is a
  complete copy of the data, so you can point Power BI or a script at it to
  compare before and after. To go back, copy its files over the files in the
  data folder. The backup folder keeps the first copy it gets: a later run
  with `--backup` never replaces it.
- The bundled US holiday table covers a wide window around the shipped dates;
  the Python script tells you if a shift falls outside it.
