"""Shift every date in the Corvellan Home & Living data kit coherently.

Run it from the folder that holds the extracted data files, for example
`python scripts/shift-dates.py --end-date 2027-12-31`. It works on exactly one
folder of data: the one that holds the script or the folder above it, or the
folder you run it from when the script sits elsewhere. When more than one of
those holds kit files (a copy of the kit next to the download, say), it stops
and asks you to name the folder with --data. It shifts every date
column and every YYYYMMDD integer key, keeps monthly columns on their month
boundary, and rebuilds the calendar table's derived fields, so the kit stays
internally consistent.

Usage:
  python shift-dates.py --end-date 2027-12-31   # end near this date, in whole 52-week years
  python shift-dates.py --end-date 2027-12-31 --nearest-week   # end within 3 days of it (seasons drift)
  python shift-dates.py --end-date 2027-12-31 --exact   # end exactly on it (weekdays move)
  python shift-dates.py --days 364              # shift by whole days (multiples of 7 keep weekdays)
  python shift-dates.py --days 364 --dry-run    # preview without writing

Seasons and weekdays: --end-date moves the dates by whole 52-week years (364
days each), the number of them that lands nearest the date you give. Every
Saturday stays a Saturday, and most holiday peaks stay on their holiday in
the rebuilt calendar. A 52-week year is a day or two shorter than a calendar
year, so no single shift keeps every holiday in place: a holiday set as the
nth or last weekday of its month (Memorial Day, Labor Day) can land a week
away from the days that were shipped as it, and a fixed-date holiday
(Christmas Day) moves a day or two. After every shift the script lists each
holiday, and each named event planned around one, that moved off its
holiday, and by how many days. The window ends up to half a year from the
date you give; the script prints the end date it lands on. Pass
--nearest-week to land within 3 days of your date instead: weekdays stay,
but seasonal peaks and named events move further from their holidays. Pass
--exact to land on your date exactly; any shift that is not a multiple of 7
days, and any month shift, moves every date to another weekday, and the
script says so.

Day shifts are always safe. Monthly columns (a sales month, a snapshot month)
stay on the 1st (or the last day) of their month: a column built from a daily
date is re-derived from the shifted date, and the others move by the nearest
whole number of months. A month shift is validated first: calendar-month
arithmetic clamps the day of month (Jul 31 + 7 months = Feb 28), so a month
shift that would collapse two real dates into one is refused before any file
changes, with an equivalent day shift suggested instead.

The script measures from the shipped dates. If the files were shifted already,
--days and --months stop and say so; pass --again to shift them further.
--end-date measures from the dates the files hold now.

Options:
  --nearest-week  With --end-date, round to the nearest whole week, not the nearest 52-week year.
  --exact     With --end-date, land on that date exactly even if weekdays move.
  --dry-run   Show the before/after date ranges without changing any file.
  --backup    First copy every data file (all tables) into a folder beside the data
              folder, named after it with -pre-shift-backup added (never inside the
              data folder). A later run keeps that first copy.
  --again     Allow --days or --months on files that were already shifted.
  --data DIR  The folder of data files to shift (only that folder changes).

Safety: every shifted file is written in full beside its original before any
original is replaced, so a run that stops part way (Ctrl-C, a closed terminal)
changes nothing, or is finished by the next run. Before it starts, the script
checks that every table sits at the same offset from the shipped dates, and
refuses to shift a folder that holds a mix. The run needs free disk space for
one more copy of the data while it works.

Requires Python 3.10+ and polars (pip install polars). Files are rewritten in
place; keep your original download if you want to return to the shipped dates.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import signal
import sys
from datetime import date, timedelta
from pathlib import Path

try:
    import polars as pl
except ImportError:  # pragma: no cover - buyer environment guard
    sys.exit("This script needs the polars package: pip install polars")

CONFIG = json.loads(r"""
{
  "kit_id": "corvellan-home",
  "parquet_compression": "snappy",
  "tables": [
    {
      "name": "dim_date",
      "kind": "calendar",
      "date_column": "date",
      "whole_years": true,
      "shipped_bounds": [
        "2023-01-01",
        "2026-12-31"
      ],
      "columns": [
        {
          "name": "date",
          "kind": "spine",
          "expr": null,
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "date_key",
          "kind": "expression",
          "expr": "col('date').dt.strftime('%Y%m%d').cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "year",
          "kind": "expression",
          "expr": "col('date').dt.year()",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "month_num",
          "kind": "expression",
          "expr": "col('date').dt.month()",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "month_name",
          "kind": "expression",
          "expr": "col('date').dt.strftime('%B')",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "quarter_num",
          "kind": "expression",
          "expr": "col('date').dt.quarter()",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "week_num",
          "kind": "expression",
          "expr": "col('date').dt.week()",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "day",
          "kind": "expression",
          "expr": "col('date').dt.day()",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "day_of_week",
          "kind": "expression",
          "expr": "col('date').dt.weekday()",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "day_name",
          "kind": "expression",
          "expr": "col('date').dt.strftime('%A')",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "day_short",
          "kind": "expression",
          "expr": "col('date').dt.strftime('%a')",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "day_of_year",
          "kind": "expression",
          "expr": "col('date').dt.ordinal_day()",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "is_weekend",
          "kind": "expression",
          "expr": "col('day_of_week') >= 6",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "is_weekday",
          "kind": "expression",
          "expr": "col('day_of_week') < 6",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "month_year_id",
          "kind": "expression",
          "expr": "((col('year') * 100) + col('month_num')).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "month_year_label",
          "kind": "expression",
          "expr": "col('date').dt.strftime('%b %Y')",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "month_start_date",
          "kind": "expression",
          "expr": "col('date').dt.month_start()",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "quarter_year_id",
          "kind": "expression",
          "expr": "((col('year') * 10) + col('quarter_num')).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "quarter_year_label",
          "kind": "expression",
          "expr": "pl.concat_str([pl.lit('Q'), col('quarter_num').cast(pl.Utf8), pl.lit(' '), col('year').cast(pl.Utf8)])",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "week_year_id",
          "kind": "expression",
          "expr": "col('date').dt.strftime('%G%V').cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "week_year_label",
          "kind": "expression",
          "expr": "pl.concat_str([pl.lit('W'), col('week_num').cast(pl.Utf8).str.zfill(2), pl.lit(' '), col('date').dt.strftime('%G')])",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_year",
          "kind": "fiscal",
          "expr": null,
          "fiscal_field": "fiscal_year",
          "fy_start_month": 2,
          "fiscal_mode": "calendar_months",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_quarter",
          "kind": "fiscal",
          "expr": null,
          "fiscal_field": "fiscal_quarter",
          "fy_start_month": 2,
          "fiscal_mode": "calendar_months",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_month",
          "kind": "fiscal",
          "expr": null,
          "fiscal_field": "fiscal_month",
          "fy_start_month": 2,
          "fiscal_mode": "calendar_months",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_year_label",
          "kind": "expression",
          "expr": "pl.concat_str([pl.lit('FY'), col('fiscal_year').cast(pl.Utf8)])",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_period_sort",
          "kind": "expression",
          "expr": "((col('fiscal_year').cast(pl.Int32) * 100) + col('fiscal_month').cast(pl.Int32)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_period_label",
          "kind": "expression",
          "expr": "pl.concat_str([pl.lit('FY'), col('fiscal_year').cast(pl.Utf8), pl.lit(' P'), col('fiscal_month').cast(pl.Utf8).str.zfill(2)])",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_quarter_sort",
          "kind": "expression",
          "expr": "((col('fiscal_year').cast(pl.Int32) * 10) + col('fiscal_quarter').cast(pl.Int32)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_quarter_label",
          "kind": "expression",
          "expr": "pl.concat_str([pl.lit('FY'), col('fiscal_year').cast(pl.Utf8), pl.lit(' Q'), col('fiscal_quarter').cast(pl.Utf8)])",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_month_name",
          "kind": "expression",
          "expr": "col('date').dt.strftime('%B')",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_week_year",
          "kind": "expression",
          "expr": "((col('date') + pl.duration(days=(3 - (col('date').dt.weekday() % 7)).cast(pl.Int64))).cast(pl.Date).dt.year() + ((col('date') + pl.duration(days=(3 - (col('date').dt.weekday() % 7)).cast(pl.Int64))).cast(pl.Date).dt.month() >= 2).cast(pl.Int32)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_week",
          "kind": "expression",
          "expr": "(((((col('date') + pl.duration(days=(3 - (col('date').dt.weekday() % 7)).cast(pl.Int64))).cast(pl.Date)) - pl.date(col('fiscal_week_year').cast(pl.Int32) - 1, 2, 1)).dt.total_days() // 7) + 1).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_week_sort",
          "kind": "expression",
          "expr": "((col('fiscal_week_year').cast(pl.Int32) * 100) + col('fiscal_week').cast(pl.Int32)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "fiscal_week_label",
          "kind": "expression",
          "expr": "pl.concat_str([pl.lit('FY'), col('fiscal_week_year').cast(pl.Utf8), pl.lit(' W'), col('fiscal_week').cast(pl.Utf8).str.zfill(2)])",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "retail_period",
          "kind": "expression",
          "expr": "pl.when(col('fiscal_week') <= 4).then(pl.lit(1)).when(col('fiscal_week') <= 9).then(pl.lit(2)).when(col('fiscal_week') <= 13).then(pl.lit(3)).when(col('fiscal_week') <= 17).then(pl.lit(4)).when(col('fiscal_week') <= 22).then(pl.lit(5)).when(col('fiscal_week') <= 26).then(pl.lit(6)).when(col('fiscal_week') <= 30).then(pl.lit(7)).when(col('fiscal_week') <= 35).then(pl.lit(8)).when(col('fiscal_week') <= 39).then(pl.lit(9)).when(col('fiscal_week') <= 43).then(pl.lit(10)).when(col('fiscal_week') <= 48).then(pl.lit(11)).otherwise(pl.lit(12)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "retail_period_name",
          "kind": "expression",
          "expr": "pl.when(col('retail_period') == 1).then(pl.lit('February')).when(col('retail_period') == 2).then(pl.lit('March')).when(col('retail_period') == 3).then(pl.lit('April')).when(col('retail_period') == 4).then(pl.lit('May')).when(col('retail_period') == 5).then(pl.lit('June')).when(col('retail_period') == 6).then(pl.lit('July')).when(col('retail_period') == 7).then(pl.lit('August')).when(col('retail_period') == 8).then(pl.lit('September')).when(col('retail_period') == 9).then(pl.lit('October')).when(col('retail_period') == 10).then(pl.lit('November')).when(col('retail_period') == 11).then(pl.lit('December')).otherwise(pl.lit('January'))",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "retail_quarter",
          "kind": "expression",
          "expr": "(((col('retail_period') - 1) // 3) + 1).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "retail_period_sort",
          "kind": "expression",
          "expr": "((col('fiscal_week_year').cast(pl.Int32) * 100) + col('retail_period').cast(pl.Int32)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "retail_period_label",
          "kind": "expression",
          "expr": "pl.concat_str([pl.lit('FY'), col('fiscal_week_year').cast(pl.Utf8), pl.lit(' P'), col('retail_period').cast(pl.Utf8).str.zfill(2), pl.lit(' '), col('retail_period_name').str.slice(0, 3)])",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "is_week_53",
          "kind": "expression",
          "expr": "col('fiscal_week') == 53",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "us_holiday_name",
          "kind": "holiday",
          "expr": null,
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": "holiday_name"
        },
        {
          "name": "is_us_holiday",
          "kind": "expression",
          "expr": "col('us_holiday_name').is_not_null() & (col('date').dt.weekday() <= 5)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "showrooms_closed_flag",
          "kind": "expression",
          "expr": "((col('month_num') == 11) & (col('day_of_week') == 4) & (col('day') >= 22) & (col('day') <= 28)) | ((col('month_num') == 12) & (col('day') == 25))",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "retail_season",
          "kind": "expression",
          "expr": "pl.when(col('month_num') <= 2).then(pl.lit('Winter Clearance')).when(col('month_num') <= 5).then(pl.lit('Spring and Outdoor')).when(col('month_num') <= 8).then(pl.lit('Summer')).when(col('month_num') <= 10).then(pl.lit('Fall Refresh')).otherwise(pl.lit('Holiday'))",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "retail_season_sort",
          "kind": "expression",
          "expr": "pl.when(col('month_num') <= 2).then(pl.lit(1)).when(col('month_num') <= 5).then(pl.lit(2)).when(col('month_num') <= 8).then(pl.lit(3)).when(col('month_num') <= 10).then(pl.lit(4)).otherwise(pl.lit(5)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "in_analysis_window_flag",
          "kind": "expression",
          "expr": "((col('date') - col('__shift_spine_min')).dt.total_days() >= 365) & ((col('date') - col('__shift_spine_min')).dt.total_days() <= 1095)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "promotion_id",
          "kind": "expression",
          "expr": "pl.when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(369, 385)).then(pl.lit(1)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(408, 409)).then(pl.lit(2)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(411, 414)).then(pl.lit(3)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(428, 434)).then(pl.lit(4)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(443, 444)).then(pl.lit(5)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(446, 462)).then(pl.lit(6)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(472, 483)).then(pl.lit(7)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(499, 500)).then(pl.lit(8)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(502, 512)).then(pl.lit(9)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(529, 532)).then(pl.lit(10)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(544, 560)).then(pl.lit(11)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(582, 595)).then(pl.lit(12)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(597, 598)).then(pl.lit(13)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(605, 610)).then(pl.lit(14)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(627, 630)).then(pl.lit(15)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(647, 652)).then(pl.lit(16)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(660, 661)).then(pl.lit(17)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(674, 675)).then(pl.lit(18)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(696, 702)).then(pl.lit(19)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(705, 714)).then(pl.lit(20)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(733, 749)).then(pl.lit(21)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(772, 773)).then(pl.lit(22)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(775, 778)).then(pl.lit(23)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(792, 798)).then(pl.lit(24)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(807, 808)).then(pl.lit(25)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(810, 826)).then(pl.lit(26)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(836, 847)).then(pl.lit(27)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(863, 864)).then(pl.lit(28)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(866, 876)).then(pl.lit(29)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(893, 896)).then(pl.lit(30)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(908, 924)).then(pl.lit(31)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(946, 959)).then(pl.lit(32)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(961, 962)).then(pl.lit(33)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(969, 974)).then(pl.lit(34)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(991, 994)).then(pl.lit(35)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1011, 1016)).then(pl.lit(36)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1024, 1025)).then(pl.lit(37)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1027, 1036)).then(pl.lit(38)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1038, 1039)).then(pl.lit(39)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1060, 1066)).then(pl.lit(40)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1069, 1078)).then(pl.lit(41)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1097, 1113)).then(pl.lit(42)).otherwise(pl.lit(None, dtype=pl.Int32)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "promotion_event_name",
          "kind": "expression",
          "expr": "pl.when(col('promotion_id').is_in([2, 22])).then(pl.lit('App Exclusive: Bedding and Bath Flash Sale')).when(col('promotion_id').is_in([17, 37])).then(pl.lit('App Exclusive: Fall Tabletop Flash Sale')).when(col('promotion_id').is_in([18, 39])).then(pl.lit('App Exclusive: Holiday Decor Flash Sale')).when(col('promotion_id').is_in([13, 33])).then(pl.lit('App Exclusive: Lighting Flash Sale')).when(col('promotion_id').is_in([8, 28])).then(pl.lit('App Exclusive: Rug Flash Sale')).when(col('promotion_id').is_in([5, 25])).then(pl.lit('App Exclusive: Spring Decor Flash Sale')).when(col('promotion_id').is_in([38])).then(pl.lit('Bedroom Event')).when(col('promotion_id').is_in([19, 40])).then(pl.lit('Black Friday Week Sale')).when(col('promotion_id').is_in([10, 30])).then(pl.lit('Circle Member Days, June')).when(col('promotion_id').is_in([15, 35])).then(pl.lit('Circle Member Days, September')).when(col('promotion_id').is_in([4, 24])).then(pl.lit('Free White-Glove Delivery Week')).when(col('promotion_id').is_in([16, 36])).then(pl.lit('Friends & Family Event')).when(col('promotion_id').is_in([20, 41])).then(pl.lit('Holiday Gifting Event')).when(col('promotion_id').is_in([12, 32])).then(pl.lit('Home Office Event')).when(col('promotion_id').is_in([14, 34])).then(pl.lit('Labor Day Sale')).when(col('promotion_id').is_in([9, 29])).then(pl.lit('Memorial Day Sale')).when(col('promotion_id').is_in([6, 26])).then(pl.lit('Outdoor Kickoff')).when(col('promotion_id').is_in([3, 23])).then(pl.lit('Presidents Day Furniture Sale')).when(col('promotion_id').is_in([7, 27])).then(pl.lit('Spring Refresh Event')).when(col('promotion_id').is_in([11, 31])).then(pl.lit('Summer Semi-Annual Sale')).when(col('promotion_id').is_in([1, 21, 42])).then(pl.lit('Winter Semi-Annual Sale')).otherwise(pl.lit(None, dtype=pl.Utf8))",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "promotion_event_sort",
          "kind": "expression",
          "expr": "pl.when(col('promotion_id').is_in([2, 22])).then(pl.lit(2)).when(col('promotion_id').is_in([17, 37])).then(pl.lit(17)).when(col('promotion_id').is_in([18, 39])).then(pl.lit(19)).when(col('promotion_id').is_in([13, 33])).then(pl.lit(13)).when(col('promotion_id').is_in([8, 28])).then(pl.lit(8)).when(col('promotion_id').is_in([5, 25])).then(pl.lit(5)).when(col('promotion_id').is_in([38])).then(pl.lit(18)).when(col('promotion_id').is_in([19, 40])).then(pl.lit(20)).when(col('promotion_id').is_in([10, 30])).then(pl.lit(10)).when(col('promotion_id').is_in([15, 35])).then(pl.lit(15)).when(col('promotion_id').is_in([4, 24])).then(pl.lit(4)).when(col('promotion_id').is_in([16, 36])).then(pl.lit(16)).when(col('promotion_id').is_in([20, 41])).then(pl.lit(21)).when(col('promotion_id').is_in([12, 32])).then(pl.lit(12)).when(col('promotion_id').is_in([14, 34])).then(pl.lit(14)).when(col('promotion_id').is_in([9, 29])).then(pl.lit(9)).when(col('promotion_id').is_in([6, 26])).then(pl.lit(6)).when(col('promotion_id').is_in([3, 23])).then(pl.lit(3)).when(col('promotion_id').is_in([7, 27])).then(pl.lit(7)).when(col('promotion_id').is_in([11, 31])).then(pl.lit(11)).when(col('promotion_id').is_in([1, 21, 42])).then(pl.lit(1)).otherwise(pl.lit(None)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "promotion_type",
          "kind": "expression",
          "expr": "pl.when(col('promotion_id').is_in([2, 5, 8, 13, 17, 18, 22, 25, 28, 33, 37, 39])).then(pl.lit('App Flash')).when(col('promotion_id').is_in([3, 6, 7, 12, 20, 23, 26, 27, 32, 38, 41])).then(pl.lit('Category Percent')).when(col('promotion_id').is_in([4, 24])).then(pl.lit('Free Delivery')).when(col('promotion_id').is_in([10, 15, 30, 35])).then(pl.lit('Loyalty Event')).when(col('promotion_id').is_in([1, 9, 11, 14, 16, 19, 21, 29, 31, 34, 36, 40, 42])).then(pl.lit('Sitewide Percent')).otherwise(pl.lit(None, dtype=pl.Utf8))",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "promotion_day_flag",
          "kind": "expression",
          "expr": "col('promotion_id').is_not_null()",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "promotion_phase",
          "kind": "expression",
          "expr": "pl.when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(359, 368)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(369, 385)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(386, 392)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(401, 410)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(411, 414)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(415, 421)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(422, 427)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(428, 434)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(435, 440)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(441, 445)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(446, 462)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(463, 469)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(472, 483)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(492, 501)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(502, 512)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(513, 519)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(529, 532)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(534, 543)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(544, 560)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(561, 567)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(572, 581)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(582, 595)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(596, 600)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(601, 604)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(605, 610)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(611, 617)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(627, 630)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(637, 646)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(647, 652)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(653, 659)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(660, 661)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(674, 675)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(686, 695)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(696, 702)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(703, 709)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(710, 714)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(723, 732)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(733, 749)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(750, 756)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(765, 774)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(775, 778)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(779, 785)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(786, 791)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(792, 798)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(799, 804)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(805, 809)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(810, 826)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(827, 833)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(836, 847)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(856, 865)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(866, 876)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(877, 883)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(893, 896)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(898, 907)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(908, 924)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(925, 931)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(936, 945)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(946, 959)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(960, 964)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(965, 968)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(969, 974)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(975, 981)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(991, 994)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1001, 1010)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1011, 1016)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1017, 1021)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1022, 1026)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1027, 1036)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1037, 1043)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1050, 1059)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1060, 1066)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1067, 1073)).then(pl.lit('After Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1074, 1078)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1087, 1096)).then(pl.lit('Before Event')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1097, 1113)).then(pl.lit('Event Day')).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1114, 1120)).then(pl.lit('After Event')).otherwise(pl.lit('Regular Day'))",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "promotion_phase_sort",
          "kind": "expression",
          "expr": "pl.when(col('promotion_phase') == 'Before Event').then(pl.lit(1)).when(col('promotion_phase') == 'Event Day').then(pl.lit(2)).when(col('promotion_phase') == 'After Event').then(pl.lit(3)).when(col('promotion_phase') == 'Regular Day').then(pl.lit(4)).otherwise(pl.lit(4)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "phase_promotion_id",
          "kind": "expression",
          "expr": "pl.when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(359, 392)).then(pl.lit(1)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(401, 421)).then(pl.lit(3)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(422, 440)).then(pl.lit(4)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(441, 469)).then(pl.lit(6)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(472, 483)).then(pl.lit(7)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(492, 519)).then(pl.lit(9)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(529, 532)).then(pl.lit(10)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(534, 567)).then(pl.lit(11)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(572, 600)).then(pl.lit(12)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(601, 617)).then(pl.lit(14)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(627, 630)).then(pl.lit(15)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(637, 659)).then(pl.lit(16)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(660, 661)).then(pl.lit(17)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(674, 675)).then(pl.lit(18)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(686, 709)).then(pl.lit(19)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(710, 714)).then(pl.lit(20)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(723, 756)).then(pl.lit(21)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(765, 785)).then(pl.lit(23)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(786, 804)).then(pl.lit(24)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(805, 833)).then(pl.lit(26)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(836, 847)).then(pl.lit(27)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(856, 883)).then(pl.lit(29)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(893, 896)).then(pl.lit(30)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(898, 931)).then(pl.lit(31)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(936, 964)).then(pl.lit(32)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(965, 981)).then(pl.lit(34)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(991, 994)).then(pl.lit(35)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1001, 1021)).then(pl.lit(36)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1022, 1043)).then(pl.lit(38)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1050, 1073)).then(pl.lit(40)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1074, 1078)).then(pl.lit(41)).when((col('date') - col('__shift_spine_min')).dt.total_days().is_between(1087, 1120)).then(pl.lit(42)).otherwise(pl.lit(None, dtype=pl.Int32)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "phase_event_name",
          "kind": "expression",
          "expr": "pl.when(col('phase_promotion_id').is_in([2, 22])).then(pl.lit('App Exclusive: Bedding and Bath Flash Sale')).when(col('phase_promotion_id').is_in([17, 37])).then(pl.lit('App Exclusive: Fall Tabletop Flash Sale')).when(col('phase_promotion_id').is_in([18, 39])).then(pl.lit('App Exclusive: Holiday Decor Flash Sale')).when(col('phase_promotion_id').is_in([13, 33])).then(pl.lit('App Exclusive: Lighting Flash Sale')).when(col('phase_promotion_id').is_in([8, 28])).then(pl.lit('App Exclusive: Rug Flash Sale')).when(col('phase_promotion_id').is_in([5, 25])).then(pl.lit('App Exclusive: Spring Decor Flash Sale')).when(col('phase_promotion_id').is_in([38])).then(pl.lit('Bedroom Event')).when(col('phase_promotion_id').is_in([19, 40])).then(pl.lit('Black Friday Week Sale')).when(col('phase_promotion_id').is_in([10, 30])).then(pl.lit('Circle Member Days, June')).when(col('phase_promotion_id').is_in([15, 35])).then(pl.lit('Circle Member Days, September')).when(col('phase_promotion_id').is_in([4, 24])).then(pl.lit('Free White-Glove Delivery Week')).when(col('phase_promotion_id').is_in([16, 36])).then(pl.lit('Friends & Family Event')).when(col('phase_promotion_id').is_in([20, 41])).then(pl.lit('Holiday Gifting Event')).when(col('phase_promotion_id').is_in([12, 32])).then(pl.lit('Home Office Event')).when(col('phase_promotion_id').is_in([14, 34])).then(pl.lit('Labor Day Sale')).when(col('phase_promotion_id').is_in([9, 29])).then(pl.lit('Memorial Day Sale')).when(col('phase_promotion_id').is_in([6, 26])).then(pl.lit('Outdoor Kickoff')).when(col('phase_promotion_id').is_in([3, 23])).then(pl.lit('Presidents Day Furniture Sale')).when(col('phase_promotion_id').is_in([7, 27])).then(pl.lit('Spring Refresh Event')).when(col('phase_promotion_id').is_in([11, 31])).then(pl.lit('Summer Semi-Annual Sale')).when(col('phase_promotion_id').is_in([1, 21, 42])).then(pl.lit('Winter Semi-Annual Sale')).otherwise(pl.lit(None, dtype=pl.Utf8))",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "phase_event_sort",
          "kind": "expression",
          "expr": "pl.when(col('phase_promotion_id').is_in([2, 22])).then(pl.lit(2)).when(col('phase_promotion_id').is_in([17, 37])).then(pl.lit(17)).when(col('phase_promotion_id').is_in([18, 39])).then(pl.lit(19)).when(col('phase_promotion_id').is_in([13, 33])).then(pl.lit(13)).when(col('phase_promotion_id').is_in([8, 28])).then(pl.lit(8)).when(col('phase_promotion_id').is_in([5, 25])).then(pl.lit(5)).when(col('phase_promotion_id').is_in([38])).then(pl.lit(18)).when(col('phase_promotion_id').is_in([19, 40])).then(pl.lit(20)).when(col('phase_promotion_id').is_in([10, 30])).then(pl.lit(10)).when(col('phase_promotion_id').is_in([15, 35])).then(pl.lit(15)).when(col('phase_promotion_id').is_in([4, 24])).then(pl.lit(4)).when(col('phase_promotion_id').is_in([16, 36])).then(pl.lit(16)).when(col('phase_promotion_id').is_in([20, 41])).then(pl.lit(21)).when(col('phase_promotion_id').is_in([12, 32])).then(pl.lit(12)).when(col('phase_promotion_id').is_in([14, 34])).then(pl.lit(14)).when(col('phase_promotion_id').is_in([9, 29])).then(pl.lit(9)).when(col('phase_promotion_id').is_in([6, 26])).then(pl.lit(6)).when(col('phase_promotion_id').is_in([3, 23])).then(pl.lit(3)).when(col('phase_promotion_id').is_in([7, 27])).then(pl.lit(7)).when(col('phase_promotion_id').is_in([11, 31])).then(pl.lit(11)).when(col('phase_promotion_id').is_in([1, 21, 42])).then(pl.lit(1)).otherwise(pl.lit(None)).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "days_from_event_start",
          "kind": "expression",
          "expr": "((col('date') - col('__shift_spine_min')).dt.total_days() - pl.when(col('phase_promotion_id') == 1).then(pl.lit(369)).when(col('phase_promotion_id') == 2).then(pl.lit(408)).when(col('phase_promotion_id') == 3).then(pl.lit(411)).when(col('phase_promotion_id') == 4).then(pl.lit(428)).when(col('phase_promotion_id') == 5).then(pl.lit(443)).when(col('phase_promotion_id') == 6).then(pl.lit(446)).when(col('phase_promotion_id') == 7).then(pl.lit(472)).when(col('phase_promotion_id') == 8).then(pl.lit(499)).when(col('phase_promotion_id') == 9).then(pl.lit(502)).when(col('phase_promotion_id') == 10).then(pl.lit(529)).when(col('phase_promotion_id') == 11).then(pl.lit(544)).when(col('phase_promotion_id') == 12).then(pl.lit(582)).when(col('phase_promotion_id') == 13).then(pl.lit(597)).when(col('phase_promotion_id') == 14).then(pl.lit(605)).when(col('phase_promotion_id') == 15).then(pl.lit(627)).when(col('phase_promotion_id') == 16).then(pl.lit(647)).when(col('phase_promotion_id') == 17).then(pl.lit(660)).when(col('phase_promotion_id') == 18).then(pl.lit(674)).when(col('phase_promotion_id') == 19).then(pl.lit(696)).when(col('phase_promotion_id') == 20).then(pl.lit(705)).when(col('phase_promotion_id') == 21).then(pl.lit(733)).when(col('phase_promotion_id') == 22).then(pl.lit(772)).when(col('phase_promotion_id') == 23).then(pl.lit(775)).when(col('phase_promotion_id') == 24).then(pl.lit(792)).when(col('phase_promotion_id') == 25).then(pl.lit(807)).when(col('phase_promotion_id') == 26).then(pl.lit(810)).when(col('phase_promotion_id') == 27).then(pl.lit(836)).when(col('phase_promotion_id') == 28).then(pl.lit(863)).when(col('phase_promotion_id') == 29).then(pl.lit(866)).when(col('phase_promotion_id') == 30).then(pl.lit(893)).when(col('phase_promotion_id') == 31).then(pl.lit(908)).when(col('phase_promotion_id') == 32).then(pl.lit(946)).when(col('phase_promotion_id') == 33).then(pl.lit(961)).when(col('phase_promotion_id') == 34).then(pl.lit(969)).when(col('phase_promotion_id') == 35).then(pl.lit(991)).when(col('phase_promotion_id') == 36).then(pl.lit(1011)).when(col('phase_promotion_id') == 37).then(pl.lit(1024)).when(col('phase_promotion_id') == 38).then(pl.lit(1027)).when(col('phase_promotion_id') == 39).then(pl.lit(1038)).when(col('phase_promotion_id') == 40).then(pl.lit(1060)).when(col('phase_promotion_id') == 41).then(pl.lit(1069)).when(col('phase_promotion_id') == 42).then(pl.lit(1097)).otherwise(pl.lit(None))).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        },
        {
          "name": "phase_event_label",
          "kind": "lookup",
          "expr": null,
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null,
          "lookup": {
            "fk_column": "phase_promotion_id",
            "table": "dim_promotion",
            "ref_key": "promotion_id",
            "ref_value": "promotion_name"
          }
        },
        {
          "name": "phase_event_year",
          "kind": "expression",
          "expr": "col('phase_event_label').str.slice(-4).cast(pl.Int32)",
          "fiscal_field": null,
          "fy_start_month": 2,
          "fiscal_mode": "weeks_445",
          "week_start": "sunday",
          "holiday_output": null
        }
      ]
    },
    {
      "name": "dim_distribution_center",
      "kind": "plain",
      "date_columns": [
        "opened_date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "opened_date",
        "shipped": "2015-04-20",
        "grain": "day"
      }
    },
    {
      "name": "dim_store",
      "kind": "plain",
      "date_columns": [
        "open_date",
        "close_date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [
        {
          "name": "comp_start_date",
          "grain": "start",
          "expr": null
        }
      ],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [
        "comp_start_date"
      ],
      "mark": {
        "column": "open_date",
        "shipped": "2025-04-12",
        "grain": "day"
      }
    },
    {
      "name": "dim_channel",
      "kind": "plain",
      "date_columns": [],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [
        "launch_year"
      ],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": null
    },
    {
      "name": "dim_supplier",
      "kind": "plain",
      "date_columns": [],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [
        "vendor_since_year"
      ],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": null
    },
    {
      "name": "dim_product",
      "kind": "plain",
      "date_columns": [
        "launch_date",
        "discontinued_date",
        "list_price_change_date",
        "unit_cost_change_date",
        "planned_discontinued_date",
        "clearance_start_date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "launch_date",
        "shipped": "2025-11-26",
        "grain": "day"
      }
    },
    {
      "name": "dim_promotion",
      "kind": "plain",
      "date_columns": [
        "start_date",
        "end_date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [
        {
          "name": "promotion_name",
          "date_column": "start_date",
          "form": "year"
        },
        {
          "name": "promotion_code",
          "date_column": "start_date",
          "form": "code_yy"
        }
      ],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "start_date",
        "shipped": "2026-01-02",
        "grain": "day"
      }
    },
    {
      "name": "dim_associate",
      "kind": "plain",
      "date_columns": [
        "hire_date",
        "termination_date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "hire_date",
        "shipped": "2025-12-31",
        "grain": "day"
      }
    },
    {
      "name": "dim_customer",
      "kind": "plain",
      "date_columns": [
        "customer_since_date",
        "circle_enrolled_date",
        "first_order_date_in_window",
        "last_order_date_in_window"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "customer_since_date",
        "shipped": "2025-12-31",
        "grain": "day"
      }
    },
    {
      "name": "fact_order",
      "kind": "plain",
      "date_columns": [
        "order_date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "order_date",
        "shipped": "2025-12-31",
        "grain": "day"
      }
    },
    {
      "name": "fact_order_line",
      "kind": "plain",
      "date_columns": [
        "order_date",
        "promised_date",
        "backorder_receipt_date",
        "dispatch_date",
        "ready_for_pickup_date",
        "fulfilled_date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [
        {
          "name": "sales_month",
          "grain": "start",
          "expr": "col('order_date').dt.month_start()"
        }
      ],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "order_date",
        "shipped": "2025-12-31",
        "grain": "day"
      }
    },
    {
      "name": "fact_delivery",
      "kind": "plain",
      "date_columns": [
        "order_date",
        "promised_date",
        "dispatch_date",
        "delivered_date",
        "ready_for_pickup_date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "order_date",
        "shipped": "2025-12-31",
        "grain": "day"
      }
    },
    {
      "name": "fact_return",
      "kind": "plain",
      "date_columns": [
        "order_date",
        "return_request_date",
        "received_date",
        "refund_date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "order_date",
        "shipped": "2025-12-29",
        "grain": "day"
      }
    },
    {
      "name": "fact_store_traffic_daily",
      "kind": "plain",
      "date_columns": [
        "date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "date",
        "shipped": "2025-12-31",
        "grain": "day"
      }
    },
    {
      "name": "fact_web_traffic_daily",
      "kind": "plain",
      "date_columns": [
        "date"
      ],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [],
      "month_keyed": [],
      "mark": {
        "column": "date",
        "shipped": "2025-12-31",
        "grain": "day"
      }
    },
    {
      "name": "fact_inventory_monthly",
      "kind": "plain",
      "date_columns": [],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [
        {
          "name": "snapshot_month",
          "grain": "start",
          "expr": null
        }
      ],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [
        "units_shipped",
        "units_returned_to_stock",
        "units_backordered",
        "units_received_for_backorders",
        "safety_stock_units",
        "supplier_shortfall_flag",
        "beginning_on_hand_units",
        "receipt_units",
        "units_liquidated",
        "ending_on_hand_units",
        "units_allocated",
        "available_units",
        "ending_inventory_cost",
        "forecast_next_month_units",
        "weeks_of_supply",
        "stock_position",
        "stock_position_sort"
      ],
      "month_keyed": [
        "unit_cost",
        "launch_month_flag",
        "clearance_flag",
        "target_cover_weeks"
      ],
      "mark": {
        "column": "snapshot_month",
        "shipped": "2025-12-01",
        "grain": "month"
      }
    },
    {
      "name": "fact_sales_plan_monthly",
      "kind": "plain",
      "date_columns": [],
      "datetime_columns": [],
      "date_key_columns": [],
      "derived_readouts": [],
      "month_columns": [
        {
          "name": "plan_month",
          "grain": "start",
          "expr": null
        }
      ],
      "month_date_keys": {},
      "year_columns": [],
      "year_text_columns": [],
      "excluded_readouts": [],
      "monthly_rollups": [
        "showroom_sales_amount",
        "remote_sales_amount",
        "actual_sales_amount",
        "prior_year_sales_amount",
        "plan_sales_amount",
        "variance_amount",
        "variance_pct"
      ],
      "month_keyed": [
        "partial_month_flag",
        "comp_store_flag",
        "trading_days"
      ],
      "mark": {
        "column": "plan_month",
        "shipped": "2025-12-01",
        "grain": "month"
      }
    }
  ],
  "holidays": {
    "2009-01-01": "New Year's Day",
    "2009-01-19": "Martin Luther King Jr. Day",
    "2009-02-16": "Washington's Birthday",
    "2009-05-25": "Memorial Day",
    "2009-07-03": "Independence Day (observed)",
    "2009-07-04": "Independence Day",
    "2009-09-07": "Labor Day",
    "2009-10-12": "Columbus Day",
    "2009-11-11": "Veterans Day",
    "2009-11-26": "Thanksgiving Day",
    "2009-12-25": "Christmas Day",
    "2010-01-01": "New Year's Day",
    "2010-01-18": "Martin Luther King Jr. Day",
    "2010-02-15": "Washington's Birthday",
    "2010-05-31": "Memorial Day",
    "2010-07-04": "Independence Day",
    "2010-07-05": "Independence Day (observed)",
    "2010-09-06": "Labor Day",
    "2010-10-11": "Columbus Day",
    "2010-11-11": "Veterans Day",
    "2010-11-25": "Thanksgiving Day",
    "2010-12-24": "Christmas Day (observed)",
    "2010-12-25": "Christmas Day",
    "2010-12-31": "New Year's Day (observed)",
    "2011-01-01": "New Year's Day",
    "2011-01-17": "Martin Luther King Jr. Day",
    "2011-02-21": "Washington's Birthday",
    "2011-05-30": "Memorial Day",
    "2011-07-04": "Independence Day",
    "2011-09-05": "Labor Day",
    "2011-10-10": "Columbus Day",
    "2011-11-11": "Veterans Day",
    "2011-11-24": "Thanksgiving Day",
    "2011-12-25": "Christmas Day",
    "2011-12-26": "Christmas Day (observed)",
    "2012-01-01": "New Year's Day",
    "2012-01-02": "New Year's Day (observed)",
    "2012-01-16": "Martin Luther King Jr. Day",
    "2012-02-20": "Washington's Birthday",
    "2012-05-28": "Memorial Day",
    "2012-07-04": "Independence Day",
    "2012-09-03": "Labor Day",
    "2012-10-08": "Columbus Day",
    "2012-11-11": "Veterans Day",
    "2012-11-12": "Veterans Day (observed)",
    "2012-11-22": "Thanksgiving Day",
    "2012-12-25": "Christmas Day",
    "2013-01-01": "New Year's Day",
    "2013-01-21": "Martin Luther King Jr. Day",
    "2013-02-18": "Washington's Birthday",
    "2013-05-27": "Memorial Day",
    "2013-07-04": "Independence Day",
    "2013-09-02": "Labor Day",
    "2013-10-14": "Columbus Day",
    "2013-11-11": "Veterans Day",
    "2013-11-28": "Thanksgiving Day",
    "2013-12-25": "Christmas Day",
    "2014-01-01": "New Year's Day",
    "2014-01-20": "Martin Luther King Jr. Day",
    "2014-02-17": "Washington's Birthday",
    "2014-05-26": "Memorial Day",
    "2014-07-04": "Independence Day",
    "2014-09-01": "Labor Day",
    "2014-10-13": "Columbus Day",
    "2014-11-11": "Veterans Day",
    "2014-11-27": "Thanksgiving Day",
    "2014-12-25": "Christmas Day",
    "2015-01-01": "New Year's Day",
    "2015-01-19": "Martin Luther King Jr. Day",
    "2015-02-16": "Washington's Birthday",
    "2015-05-25": "Memorial Day",
    "2015-07-03": "Independence Day (observed)",
    "2015-07-04": "Independence Day",
    "2015-09-07": "Labor Day",
    "2015-10-12": "Columbus Day",
    "2015-11-11": "Veterans Day",
    "2015-11-26": "Thanksgiving Day",
    "2015-12-25": "Christmas Day",
    "2016-01-01": "New Year's Day",
    "2016-01-18": "Martin Luther King Jr. Day",
    "2016-02-15": "Washington's Birthday",
    "2016-05-30": "Memorial Day",
    "2016-07-04": "Independence Day",
    "2016-09-05": "Labor Day",
    "2016-10-10": "Columbus Day",
    "2016-11-11": "Veterans Day",
    "2016-11-24": "Thanksgiving Day",
    "2016-12-25": "Christmas Day",
    "2016-12-26": "Christmas Day (observed)",
    "2017-01-01": "New Year's Day",
    "2017-01-02": "New Year's Day (observed)",
    "2017-01-16": "Martin Luther King Jr. Day",
    "2017-02-20": "Washington's Birthday",
    "2017-05-29": "Memorial Day",
    "2017-07-04": "Independence Day",
    "2017-09-04": "Labor Day",
    "2017-10-09": "Columbus Day",
    "2017-11-10": "Veterans Day (observed)",
    "2017-11-11": "Veterans Day",
    "2017-11-23": "Thanksgiving Day",
    "2017-12-25": "Christmas Day",
    "2018-01-01": "New Year's Day",
    "2018-01-15": "Martin Luther King Jr. Day",
    "2018-02-19": "Washington's Birthday",
    "2018-05-28": "Memorial Day",
    "2018-07-04": "Independence Day",
    "2018-09-03": "Labor Day",
    "2018-10-08": "Columbus Day",
    "2018-11-11": "Veterans Day",
    "2018-11-12": "Veterans Day (observed)",
    "2018-11-22": "Thanksgiving Day",
    "2018-12-25": "Christmas Day",
    "2019-01-01": "New Year's Day",
    "2019-01-21": "Martin Luther King Jr. Day",
    "2019-02-18": "Washington's Birthday",
    "2019-05-27": "Memorial Day",
    "2019-07-04": "Independence Day",
    "2019-09-02": "Labor Day",
    "2019-10-14": "Columbus Day",
    "2019-11-11": "Veterans Day",
    "2019-11-28": "Thanksgiving Day",
    "2019-12-25": "Christmas Day",
    "2020-01-01": "New Year's Day",
    "2020-01-20": "Martin Luther King Jr. Day",
    "2020-02-17": "Washington's Birthday",
    "2020-05-25": "Memorial Day",
    "2020-07-03": "Independence Day (observed)",
    "2020-07-04": "Independence Day",
    "2020-09-07": "Labor Day",
    "2020-10-12": "Columbus Day",
    "2020-11-11": "Veterans Day",
    "2020-11-26": "Thanksgiving Day",
    "2020-12-25": "Christmas Day",
    "2021-01-01": "New Year's Day",
    "2021-01-18": "Martin Luther King Jr. Day",
    "2021-02-15": "Washington's Birthday",
    "2021-05-31": "Memorial Day",
    "2021-06-18": "Juneteenth National Independence Day (observed)",
    "2021-06-19": "Juneteenth National Independence Day",
    "2021-07-04": "Independence Day",
    "2021-07-05": "Independence Day (observed)",
    "2021-09-06": "Labor Day",
    "2021-10-11": "Columbus Day",
    "2021-11-11": "Veterans Day",
    "2021-11-25": "Thanksgiving Day",
    "2021-12-24": "Christmas Day (observed)",
    "2021-12-25": "Christmas Day",
    "2021-12-31": "New Year's Day (observed)",
    "2022-01-01": "New Year's Day",
    "2022-01-17": "Martin Luther King Jr. Day",
    "2022-02-21": "Washington's Birthday",
    "2022-05-30": "Memorial Day",
    "2022-06-19": "Juneteenth National Independence Day",
    "2022-06-20": "Juneteenth National Independence Day (observed)",
    "2022-07-04": "Independence Day",
    "2022-09-05": "Labor Day",
    "2022-10-10": "Columbus Day",
    "2022-11-11": "Veterans Day",
    "2022-11-24": "Thanksgiving Day",
    "2022-12-25": "Christmas Day",
    "2022-12-26": "Christmas Day (observed)",
    "2023-01-01": "New Year's Day",
    "2023-01-02": "New Year's Day (observed)",
    "2023-01-16": "Martin Luther King Jr. Day",
    "2023-02-20": "Washington's Birthday",
    "2023-05-29": "Memorial Day",
    "2023-06-19": "Juneteenth National Independence Day",
    "2023-07-04": "Independence Day",
    "2023-09-04": "Labor Day",
    "2023-10-09": "Columbus Day",
    "2023-11-10": "Veterans Day (observed)",
    "2023-11-11": "Veterans Day",
    "2023-11-23": "Thanksgiving Day",
    "2023-12-25": "Christmas Day",
    "2024-01-01": "New Year's Day",
    "2024-01-15": "Martin Luther King Jr. Day",
    "2024-02-19": "Washington's Birthday",
    "2024-05-27": "Memorial Day",
    "2024-06-19": "Juneteenth National Independence Day",
    "2024-07-04": "Independence Day",
    "2024-09-02": "Labor Day",
    "2024-10-14": "Columbus Day",
    "2024-11-11": "Veterans Day",
    "2024-11-28": "Thanksgiving Day",
    "2024-12-25": "Christmas Day",
    "2025-01-01": "New Year's Day",
    "2025-01-20": "Martin Luther King Jr. Day",
    "2025-02-17": "Washington's Birthday",
    "2025-05-26": "Memorial Day",
    "2025-06-19": "Juneteenth National Independence Day",
    "2025-07-04": "Independence Day",
    "2025-09-01": "Labor Day",
    "2025-10-13": "Columbus Day",
    "2025-11-11": "Veterans Day",
    "2025-11-27": "Thanksgiving Day",
    "2025-12-25": "Christmas Day",
    "2026-01-01": "New Year's Day",
    "2026-01-19": "Martin Luther King Jr. Day",
    "2026-02-16": "Washington's Birthday",
    "2026-05-25": "Memorial Day",
    "2026-06-19": "Juneteenth National Independence Day",
    "2026-07-03": "Independence Day (observed)",
    "2026-07-04": "Independence Day",
    "2026-09-07": "Labor Day",
    "2026-10-12": "Columbus Day",
    "2026-11-11": "Veterans Day",
    "2026-11-26": "Thanksgiving Day",
    "2026-12-25": "Christmas Day",
    "2027-01-01": "New Year's Day",
    "2027-01-18": "Martin Luther King Jr. Day",
    "2027-02-15": "Washington's Birthday",
    "2027-05-31": "Memorial Day",
    "2027-06-18": "Juneteenth National Independence Day (observed)",
    "2027-06-19": "Juneteenth National Independence Day",
    "2027-07-04": "Independence Day",
    "2027-07-05": "Independence Day (observed)",
    "2027-09-06": "Labor Day",
    "2027-10-11": "Columbus Day",
    "2027-11-11": "Veterans Day",
    "2027-11-25": "Thanksgiving Day",
    "2027-12-24": "Christmas Day (observed)",
    "2027-12-25": "Christmas Day",
    "2027-12-31": "New Year's Day (observed)",
    "2028-01-01": "New Year's Day",
    "2028-01-17": "Martin Luther King Jr. Day",
    "2028-02-21": "Washington's Birthday",
    "2028-05-29": "Memorial Day",
    "2028-06-19": "Juneteenth National Independence Day",
    "2028-07-04": "Independence Day",
    "2028-09-04": "Labor Day",
    "2028-10-09": "Columbus Day",
    "2028-11-10": "Veterans Day (observed)",
    "2028-11-11": "Veterans Day",
    "2028-11-23": "Thanksgiving Day",
    "2028-12-25": "Christmas Day",
    "2029-01-01": "New Year's Day",
    "2029-01-15": "Martin Luther King Jr. Day",
    "2029-02-19": "Washington's Birthday",
    "2029-05-28": "Memorial Day",
    "2029-06-19": "Juneteenth National Independence Day",
    "2029-07-04": "Independence Day",
    "2029-09-03": "Labor Day",
    "2029-10-08": "Columbus Day",
    "2029-11-11": "Veterans Day",
    "2029-11-12": "Veterans Day (observed)",
    "2029-11-22": "Thanksgiving Day",
    "2029-12-25": "Christmas Day",
    "2030-01-01": "New Year's Day",
    "2030-01-21": "Martin Luther King Jr. Day",
    "2030-02-18": "Washington's Birthday",
    "2030-05-27": "Memorial Day",
    "2030-06-19": "Juneteenth National Independence Day",
    "2030-07-04": "Independence Day",
    "2030-09-02": "Labor Day",
    "2030-10-14": "Columbus Day",
    "2030-11-11": "Veterans Day",
    "2030-11-28": "Thanksgiving Day",
    "2030-12-25": "Christmas Day",
    "2031-01-01": "New Year's Day",
    "2031-01-20": "Martin Luther King Jr. Day",
    "2031-02-17": "Washington's Birthday",
    "2031-05-26": "Memorial Day",
    "2031-06-19": "Juneteenth National Independence Day",
    "2031-07-04": "Independence Day",
    "2031-09-01": "Labor Day",
    "2031-10-13": "Columbus Day",
    "2031-11-11": "Veterans Day",
    "2031-11-27": "Thanksgiving Day",
    "2031-12-25": "Christmas Day",
    "2032-01-01": "New Year's Day",
    "2032-01-19": "Martin Luther King Jr. Day",
    "2032-02-16": "Washington's Birthday",
    "2032-05-31": "Memorial Day",
    "2032-06-18": "Juneteenth National Independence Day (observed)",
    "2032-06-19": "Juneteenth National Independence Day",
    "2032-07-04": "Independence Day",
    "2032-07-05": "Independence Day (observed)",
    "2032-09-06": "Labor Day",
    "2032-10-11": "Columbus Day",
    "2032-11-11": "Veterans Day",
    "2032-11-25": "Thanksgiving Day",
    "2032-12-24": "Christmas Day (observed)",
    "2032-12-25": "Christmas Day",
    "2032-12-31": "New Year's Day (observed)",
    "2033-01-01": "New Year's Day",
    "2033-01-17": "Martin Luther King Jr. Day",
    "2033-02-21": "Washington's Birthday",
    "2033-05-30": "Memorial Day",
    "2033-06-19": "Juneteenth National Independence Day",
    "2033-06-20": "Juneteenth National Independence Day (observed)",
    "2033-07-04": "Independence Day",
    "2033-09-05": "Labor Day",
    "2033-10-10": "Columbus Day",
    "2033-11-11": "Veterans Day",
    "2033-11-24": "Thanksgiving Day",
    "2033-12-25": "Christmas Day",
    "2033-12-26": "Christmas Day (observed)",
    "2034-01-01": "New Year's Day",
    "2034-01-02": "New Year's Day (observed)",
    "2034-01-16": "Martin Luther King Jr. Day",
    "2034-02-20": "Washington's Birthday",
    "2034-05-29": "Memorial Day",
    "2034-06-19": "Juneteenth National Independence Day",
    "2034-07-04": "Independence Day",
    "2034-09-04": "Labor Day",
    "2034-10-09": "Columbus Day",
    "2034-11-10": "Veterans Day (observed)",
    "2034-11-11": "Veterans Day",
    "2034-11-23": "Thanksgiving Day",
    "2034-12-25": "Christmas Day",
    "2035-01-01": "New Year's Day",
    "2035-01-15": "Martin Luther King Jr. Day",
    "2035-02-19": "Washington's Birthday",
    "2035-05-28": "Memorial Day",
    "2035-06-19": "Juneteenth National Independence Day",
    "2035-07-04": "Independence Day",
    "2035-09-03": "Labor Day",
    "2035-10-08": "Columbus Day",
    "2035-11-11": "Veterans Day",
    "2035-11-12": "Veterans Day (observed)",
    "2035-11-22": "Thanksgiving Day",
    "2035-12-25": "Christmas Day",
    "2036-01-01": "New Year's Day",
    "2036-01-21": "Martin Luther King Jr. Day",
    "2036-02-18": "Washington's Birthday",
    "2036-05-26": "Memorial Day",
    "2036-06-19": "Juneteenth National Independence Day",
    "2036-07-04": "Independence Day",
    "2036-09-01": "Labor Day",
    "2036-10-13": "Columbus Day",
    "2036-11-11": "Veterans Day",
    "2036-11-27": "Thanksgiving Day",
    "2036-12-25": "Christmas Day",
    "2037-01-01": "New Year's Day",
    "2037-01-19": "Martin Luther King Jr. Day",
    "2037-02-16": "Washington's Birthday",
    "2037-05-25": "Memorial Day",
    "2037-06-19": "Juneteenth National Independence Day",
    "2037-07-03": "Independence Day (observed)",
    "2037-07-04": "Independence Day",
    "2037-09-07": "Labor Day",
    "2037-10-12": "Columbus Day",
    "2037-11-11": "Veterans Day",
    "2037-11-26": "Thanksgiving Day",
    "2037-12-25": "Christmas Day",
    "2038-01-01": "New Year's Day",
    "2038-01-18": "Martin Luther King Jr. Day",
    "2038-02-15": "Washington's Birthday",
    "2038-05-31": "Memorial Day",
    "2038-06-18": "Juneteenth National Independence Day (observed)",
    "2038-06-19": "Juneteenth National Independence Day",
    "2038-07-04": "Independence Day",
    "2038-07-05": "Independence Day (observed)",
    "2038-09-06": "Labor Day",
    "2038-10-11": "Columbus Day",
    "2038-11-11": "Veterans Day",
    "2038-11-25": "Thanksgiving Day",
    "2038-12-24": "Christmas Day (observed)",
    "2038-12-25": "Christmas Day",
    "2038-12-31": "New Year's Day (observed)",
    "2039-01-01": "New Year's Day",
    "2039-01-17": "Martin Luther King Jr. Day",
    "2039-02-21": "Washington's Birthday",
    "2039-05-30": "Memorial Day",
    "2039-06-19": "Juneteenth National Independence Day",
    "2039-06-20": "Juneteenth National Independence Day (observed)",
    "2039-07-04": "Independence Day",
    "2039-09-05": "Labor Day",
    "2039-10-10": "Columbus Day",
    "2039-11-11": "Veterans Day",
    "2039-11-24": "Thanksgiving Day",
    "2039-12-25": "Christmas Day",
    "2039-12-26": "Christmas Day (observed)",
    "2040-01-01": "New Year's Day",
    "2040-01-02": "New Year's Day (observed)",
    "2040-01-16": "Martin Luther King Jr. Day",
    "2040-02-20": "Washington's Birthday",
    "2040-05-28": "Memorial Day",
    "2040-06-19": "Juneteenth National Independence Day",
    "2040-07-04": "Independence Day",
    "2040-09-03": "Labor Day",
    "2040-10-08": "Columbus Day",
    "2040-11-11": "Veterans Day",
    "2040-11-12": "Veterans Day (observed)",
    "2040-11-22": "Thanksgiving Day",
    "2040-12-25": "Christmas Day",
    "2041-01-01": "New Year's Day",
    "2041-01-21": "Martin Luther King Jr. Day",
    "2041-02-18": "Washington's Birthday",
    "2041-05-27": "Memorial Day",
    "2041-06-19": "Juneteenth National Independence Day",
    "2041-07-04": "Independence Day",
    "2041-09-02": "Labor Day",
    "2041-10-14": "Columbus Day",
    "2041-11-11": "Veterans Day",
    "2041-11-28": "Thanksgiving Day",
    "2041-12-25": "Christmas Day",
    "2042-01-01": "New Year's Day",
    "2042-01-20": "Martin Luther King Jr. Day",
    "2042-02-17": "Washington's Birthday",
    "2042-05-26": "Memorial Day",
    "2042-06-19": "Juneteenth National Independence Day",
    "2042-07-04": "Independence Day",
    "2042-09-01": "Labor Day",
    "2042-10-13": "Columbus Day",
    "2042-11-11": "Veterans Day",
    "2042-11-27": "Thanksgiving Day",
    "2042-12-25": "Christmas Day",
    "2043-01-01": "New Year's Day",
    "2043-01-19": "Martin Luther King Jr. Day",
    "2043-02-16": "Washington's Birthday",
    "2043-05-25": "Memorial Day",
    "2043-06-19": "Juneteenth National Independence Day",
    "2043-07-03": "Independence Day (observed)",
    "2043-07-04": "Independence Day",
    "2043-09-07": "Labor Day",
    "2043-10-12": "Columbus Day",
    "2043-11-11": "Veterans Day",
    "2043-11-26": "Thanksgiving Day",
    "2043-12-25": "Christmas Day",
    "2044-01-01": "New Year's Day",
    "2044-01-18": "Martin Luther King Jr. Day",
    "2044-02-15": "Washington's Birthday",
    "2044-05-30": "Memorial Day",
    "2044-06-19": "Juneteenth National Independence Day",
    "2044-06-20": "Juneteenth National Independence Day (observed)",
    "2044-07-04": "Independence Day",
    "2044-09-05": "Labor Day",
    "2044-10-10": "Columbus Day",
    "2044-11-11": "Veterans Day",
    "2044-11-24": "Thanksgiving Day",
    "2044-12-25": "Christmas Day",
    "2044-12-26": "Christmas Day (observed)",
    "2045-01-01": "New Year's Day",
    "2045-01-02": "New Year's Day (observed)",
    "2045-01-16": "Martin Luther King Jr. Day",
    "2045-02-20": "Washington's Birthday",
    "2045-05-29": "Memorial Day",
    "2045-06-19": "Juneteenth National Independence Day",
    "2045-07-04": "Independence Day",
    "2045-09-04": "Labor Day",
    "2045-10-09": "Columbus Day",
    "2045-11-10": "Veterans Day (observed)",
    "2045-11-11": "Veterans Day",
    "2045-11-23": "Thanksgiving Day",
    "2045-12-25": "Christmas Day",
    "2046-01-01": "New Year's Day",
    "2046-01-15": "Martin Luther King Jr. Day",
    "2046-02-19": "Washington's Birthday",
    "2046-05-28": "Memorial Day",
    "2046-06-19": "Juneteenth National Independence Day",
    "2046-07-04": "Independence Day",
    "2046-09-03": "Labor Day",
    "2046-10-08": "Columbus Day",
    "2046-11-11": "Veterans Day",
    "2046-11-12": "Veterans Day (observed)",
    "2046-11-22": "Thanksgiving Day",
    "2046-12-25": "Christmas Day",
    "2047-01-01": "New Year's Day",
    "2047-01-21": "Martin Luther King Jr. Day",
    "2047-02-18": "Washington's Birthday",
    "2047-05-27": "Memorial Day",
    "2047-06-19": "Juneteenth National Independence Day",
    "2047-07-04": "Independence Day",
    "2047-09-02": "Labor Day",
    "2047-10-14": "Columbus Day",
    "2047-11-11": "Veterans Day",
    "2047-11-28": "Thanksgiving Day",
    "2047-12-25": "Christmas Day",
    "2048-01-01": "New Year's Day",
    "2048-01-20": "Martin Luther King Jr. Day",
    "2048-02-17": "Washington's Birthday",
    "2048-05-25": "Memorial Day",
    "2048-06-19": "Juneteenth National Independence Day",
    "2048-07-03": "Independence Day (observed)",
    "2048-07-04": "Independence Day",
    "2048-09-07": "Labor Day",
    "2048-10-12": "Columbus Day",
    "2048-11-11": "Veterans Day",
    "2048-11-26": "Thanksgiving Day",
    "2048-12-25": "Christmas Day",
    "2049-01-01": "New Year's Day",
    "2049-01-18": "Martin Luther King Jr. Day",
    "2049-02-15": "Washington's Birthday",
    "2049-05-31": "Memorial Day",
    "2049-06-18": "Juneteenth National Independence Day (observed)",
    "2049-06-19": "Juneteenth National Independence Day",
    "2049-07-04": "Independence Day",
    "2049-07-05": "Independence Day (observed)",
    "2049-09-06": "Labor Day",
    "2049-10-11": "Columbus Day",
    "2049-11-11": "Veterans Day",
    "2049-11-25": "Thanksgiving Day",
    "2049-12-24": "Christmas Day (observed)",
    "2049-12-25": "Christmas Day",
    "2049-12-31": "New Year's Day (observed)",
    "2050-01-01": "New Year's Day",
    "2050-01-17": "Martin Luther King Jr. Day",
    "2050-02-21": "Washington's Birthday",
    "2050-05-30": "Memorial Day",
    "2050-06-19": "Juneteenth National Independence Day",
    "2050-06-20": "Juneteenth National Independence Day (observed)",
    "2050-07-04": "Independence Day",
    "2050-09-05": "Labor Day",
    "2050-10-10": "Columbus Day",
    "2050-11-11": "Veterans Day",
    "2050-11-24": "Thanksgiving Day",
    "2050-12-25": "Christmas Day",
    "2050-12-26": "Christmas Day (observed)",
    "2051-01-01": "New Year's Day",
    "2051-01-02": "New Year's Day (observed)",
    "2051-01-16": "Martin Luther King Jr. Day",
    "2051-02-20": "Washington's Birthday",
    "2051-05-29": "Memorial Day",
    "2051-06-19": "Juneteenth National Independence Day",
    "2051-07-04": "Independence Day",
    "2051-09-04": "Labor Day",
    "2051-10-09": "Columbus Day",
    "2051-11-10": "Veterans Day (observed)",
    "2051-11-11": "Veterans Day",
    "2051-11-23": "Thanksgiving Day",
    "2051-12-25": "Christmas Day",
    "2052-01-01": "New Year's Day",
    "2052-01-15": "Martin Luther King Jr. Day",
    "2052-02-19": "Washington's Birthday",
    "2052-05-27": "Memorial Day",
    "2052-06-19": "Juneteenth National Independence Day",
    "2052-07-04": "Independence Day",
    "2052-09-02": "Labor Day",
    "2052-10-14": "Columbus Day",
    "2052-11-11": "Veterans Day",
    "2052-11-28": "Thanksgiving Day",
    "2052-12-25": "Christmas Day",
    "2053-01-01": "New Year's Day",
    "2053-01-20": "Martin Luther King Jr. Day",
    "2053-02-17": "Washington's Birthday",
    "2053-05-26": "Memorial Day",
    "2053-06-19": "Juneteenth National Independence Day",
    "2053-07-04": "Independence Day",
    "2053-09-01": "Labor Day",
    "2053-10-13": "Columbus Day",
    "2053-11-11": "Veterans Day",
    "2053-11-27": "Thanksgiving Day",
    "2053-12-25": "Christmas Day",
    "2054-01-01": "New Year's Day",
    "2054-01-19": "Martin Luther King Jr. Day",
    "2054-02-16": "Washington's Birthday",
    "2054-05-25": "Memorial Day",
    "2054-06-19": "Juneteenth National Independence Day",
    "2054-07-03": "Independence Day (observed)",
    "2054-07-04": "Independence Day",
    "2054-09-07": "Labor Day",
    "2054-10-12": "Columbus Day",
    "2054-11-11": "Veterans Day",
    "2054-11-26": "Thanksgiving Day",
    "2054-12-25": "Christmas Day",
    "2055-01-01": "New Year's Day",
    "2055-01-18": "Martin Luther King Jr. Day",
    "2055-02-15": "Washington's Birthday",
    "2055-05-31": "Memorial Day",
    "2055-06-18": "Juneteenth National Independence Day (observed)",
    "2055-06-19": "Juneteenth National Independence Day",
    "2055-07-04": "Independence Day",
    "2055-07-05": "Independence Day (observed)",
    "2055-09-06": "Labor Day",
    "2055-10-11": "Columbus Day",
    "2055-11-11": "Veterans Day",
    "2055-11-25": "Thanksgiving Day",
    "2055-12-24": "Christmas Day (observed)",
    "2055-12-25": "Christmas Day",
    "2055-12-31": "New Year's Day (observed)",
    "2056-01-01": "New Year's Day",
    "2056-01-17": "Martin Luther King Jr. Day",
    "2056-02-21": "Washington's Birthday",
    "2056-05-29": "Memorial Day",
    "2056-06-19": "Juneteenth National Independence Day",
    "2056-07-04": "Independence Day",
    "2056-09-04": "Labor Day",
    "2056-10-09": "Columbus Day",
    "2056-11-10": "Veterans Day (observed)",
    "2056-11-11": "Veterans Day",
    "2056-11-23": "Thanksgiving Day",
    "2056-12-25": "Christmas Day",
    "2057-01-01": "New Year's Day",
    "2057-01-15": "Martin Luther King Jr. Day",
    "2057-02-19": "Washington's Birthday",
    "2057-05-28": "Memorial Day",
    "2057-06-19": "Juneteenth National Independence Day",
    "2057-07-04": "Independence Day",
    "2057-09-03": "Labor Day",
    "2057-10-08": "Columbus Day",
    "2057-11-11": "Veterans Day",
    "2057-11-12": "Veterans Day (observed)",
    "2057-11-22": "Thanksgiving Day",
    "2057-12-25": "Christmas Day",
    "2058-01-01": "New Year's Day",
    "2058-01-21": "Martin Luther King Jr. Day",
    "2058-02-18": "Washington's Birthday",
    "2058-05-27": "Memorial Day",
    "2058-06-19": "Juneteenth National Independence Day",
    "2058-07-04": "Independence Day",
    "2058-09-02": "Labor Day",
    "2058-10-14": "Columbus Day",
    "2058-11-11": "Veterans Day",
    "2058-11-28": "Thanksgiving Day",
    "2058-12-25": "Christmas Day",
    "2059-01-01": "New Year's Day",
    "2059-01-20": "Martin Luther King Jr. Day",
    "2059-02-17": "Washington's Birthday",
    "2059-05-26": "Memorial Day",
    "2059-06-19": "Juneteenth National Independence Day",
    "2059-07-04": "Independence Day",
    "2059-09-01": "Labor Day",
    "2059-10-13": "Columbus Day",
    "2059-11-11": "Veterans Day",
    "2059-11-27": "Thanksgiving Day",
    "2059-12-25": "Christmas Day",
    "2060-01-01": "New Year's Day",
    "2060-01-19": "Martin Luther King Jr. Day",
    "2060-02-16": "Washington's Birthday",
    "2060-05-31": "Memorial Day",
    "2060-06-18": "Juneteenth National Independence Day (observed)",
    "2060-06-19": "Juneteenth National Independence Day",
    "2060-07-04": "Independence Day",
    "2060-07-05": "Independence Day (observed)",
    "2060-09-06": "Labor Day",
    "2060-10-11": "Columbus Day",
    "2060-11-11": "Veterans Day",
    "2060-11-25": "Thanksgiving Day",
    "2060-12-24": "Christmas Day (observed)",
    "2060-12-25": "Christmas Day",
    "2060-12-31": "New Year's Day (observed)",
    "2061-01-01": "New Year's Day",
    "2061-01-17": "Martin Luther King Jr. Day",
    "2061-02-21": "Washington's Birthday",
    "2061-05-30": "Memorial Day",
    "2061-06-19": "Juneteenth National Independence Day",
    "2061-06-20": "Juneteenth National Independence Day (observed)",
    "2061-07-04": "Independence Day",
    "2061-09-05": "Labor Day",
    "2061-10-10": "Columbus Day",
    "2061-11-11": "Veterans Day",
    "2061-11-24": "Thanksgiving Day",
    "2061-12-25": "Christmas Day",
    "2061-12-26": "Christmas Day (observed)",
    "2062-01-01": "New Year's Day",
    "2062-01-02": "New Year's Day (observed)",
    "2062-01-16": "Martin Luther King Jr. Day",
    "2062-02-20": "Washington's Birthday",
    "2062-05-29": "Memorial Day",
    "2062-06-19": "Juneteenth National Independence Day",
    "2062-07-04": "Independence Day",
    "2062-09-04": "Labor Day",
    "2062-10-09": "Columbus Day",
    "2062-11-10": "Veterans Day (observed)",
    "2062-11-11": "Veterans Day",
    "2062-11-23": "Thanksgiving Day",
    "2062-12-25": "Christmas Day",
    "2063-01-01": "New Year's Day",
    "2063-01-15": "Martin Luther King Jr. Day",
    "2063-02-19": "Washington's Birthday",
    "2063-05-28": "Memorial Day",
    "2063-06-19": "Juneteenth National Independence Day",
    "2063-07-04": "Independence Day",
    "2063-09-03": "Labor Day",
    "2063-10-08": "Columbus Day",
    "2063-11-11": "Veterans Day",
    "2063-11-12": "Veterans Day (observed)",
    "2063-11-22": "Thanksgiving Day",
    "2063-12-25": "Christmas Day",
    "2064-01-01": "New Year's Day",
    "2064-01-21": "Martin Luther King Jr. Day",
    "2064-02-18": "Washington's Birthday",
    "2064-05-26": "Memorial Day",
    "2064-06-19": "Juneteenth National Independence Day",
    "2064-07-04": "Independence Day",
    "2064-09-01": "Labor Day",
    "2064-10-13": "Columbus Day",
    "2064-11-11": "Veterans Day",
    "2064-11-27": "Thanksgiving Day",
    "2064-12-25": "Christmas Day",
    "2065-01-01": "New Year's Day",
    "2065-01-19": "Martin Luther King Jr. Day",
    "2065-02-16": "Washington's Birthday",
    "2065-05-25": "Memorial Day",
    "2065-06-19": "Juneteenth National Independence Day",
    "2065-07-03": "Independence Day (observed)",
    "2065-07-04": "Independence Day",
    "2065-09-07": "Labor Day",
    "2065-10-12": "Columbus Day",
    "2065-11-11": "Veterans Day",
    "2065-11-26": "Thanksgiving Day",
    "2065-12-25": "Christmas Day",
    "2066-01-01": "New Year's Day",
    "2066-01-18": "Martin Luther King Jr. Day",
    "2066-02-15": "Washington's Birthday",
    "2066-05-31": "Memorial Day",
    "2066-06-18": "Juneteenth National Independence Day (observed)",
    "2066-06-19": "Juneteenth National Independence Day",
    "2066-07-04": "Independence Day",
    "2066-07-05": "Independence Day (observed)",
    "2066-09-06": "Labor Day",
    "2066-10-11": "Columbus Day",
    "2066-11-11": "Veterans Day",
    "2066-11-25": "Thanksgiving Day",
    "2066-12-24": "Christmas Day (observed)",
    "2066-12-25": "Christmas Day",
    "2066-12-31": "New Year's Day (observed)",
    "2067-01-01": "New Year's Day",
    "2067-01-17": "Martin Luther King Jr. Day",
    "2067-02-21": "Washington's Birthday",
    "2067-05-30": "Memorial Day",
    "2067-06-19": "Juneteenth National Independence Day",
    "2067-06-20": "Juneteenth National Independence Day (observed)",
    "2067-07-04": "Independence Day",
    "2067-09-05": "Labor Day",
    "2067-10-10": "Columbus Day",
    "2067-11-11": "Veterans Day",
    "2067-11-24": "Thanksgiving Day",
    "2067-12-25": "Christmas Day",
    "2067-12-26": "Christmas Day (observed)",
    "2068-01-01": "New Year's Day",
    "2068-01-02": "New Year's Day (observed)",
    "2068-01-16": "Martin Luther King Jr. Day",
    "2068-02-20": "Washington's Birthday",
    "2068-05-28": "Memorial Day",
    "2068-06-19": "Juneteenth National Independence Day",
    "2068-07-04": "Independence Day",
    "2068-09-03": "Labor Day",
    "2068-10-08": "Columbus Day",
    "2068-11-11": "Veterans Day",
    "2068-11-12": "Veterans Day (observed)",
    "2068-11-22": "Thanksgiving Day",
    "2068-12-25": "Christmas Day",
    "2069-01-01": "New Year's Day",
    "2069-01-21": "Martin Luther King Jr. Day",
    "2069-02-18": "Washington's Birthday",
    "2069-05-27": "Memorial Day",
    "2069-06-19": "Juneteenth National Independence Day",
    "2069-07-04": "Independence Day",
    "2069-09-02": "Labor Day",
    "2069-10-14": "Columbus Day",
    "2069-11-11": "Veterans Day",
    "2069-11-28": "Thanksgiving Day",
    "2069-12-25": "Christmas Day",
    "2070-01-01": "New Year's Day",
    "2070-01-20": "Martin Luther King Jr. Day",
    "2070-02-17": "Washington's Birthday",
    "2070-05-26": "Memorial Day",
    "2070-06-19": "Juneteenth National Independence Day",
    "2070-07-04": "Independence Day",
    "2070-09-01": "Labor Day",
    "2070-10-13": "Columbus Day",
    "2070-11-11": "Veterans Day",
    "2070-11-27": "Thanksgiving Day",
    "2070-12-25": "Christmas Day",
    "2071-01-01": "New Year's Day",
    "2071-01-19": "Martin Luther King Jr. Day",
    "2071-02-16": "Washington's Birthday",
    "2071-05-25": "Memorial Day",
    "2071-06-19": "Juneteenth National Independence Day",
    "2071-07-03": "Independence Day (observed)",
    "2071-07-04": "Independence Day",
    "2071-09-07": "Labor Day",
    "2071-10-12": "Columbus Day",
    "2071-11-11": "Veterans Day",
    "2071-11-26": "Thanksgiving Day",
    "2071-12-25": "Christmas Day",
    "2072-01-01": "New Year's Day",
    "2072-01-18": "Martin Luther King Jr. Day",
    "2072-02-15": "Washington's Birthday",
    "2072-05-30": "Memorial Day",
    "2072-06-19": "Juneteenth National Independence Day",
    "2072-06-20": "Juneteenth National Independence Day (observed)",
    "2072-07-04": "Independence Day",
    "2072-09-05": "Labor Day",
    "2072-10-10": "Columbus Day",
    "2072-11-11": "Veterans Day",
    "2072-11-24": "Thanksgiving Day",
    "2072-12-25": "Christmas Day",
    "2072-12-26": "Christmas Day (observed)",
    "2073-01-01": "New Year's Day",
    "2073-01-02": "New Year's Day (observed)",
    "2073-01-16": "Martin Luther King Jr. Day",
    "2073-02-20": "Washington's Birthday",
    "2073-05-29": "Memorial Day",
    "2073-06-19": "Juneteenth National Independence Day",
    "2073-07-04": "Independence Day",
    "2073-09-04": "Labor Day",
    "2073-10-09": "Columbus Day",
    "2073-11-10": "Veterans Day (observed)",
    "2073-11-11": "Veterans Day",
    "2073-11-23": "Thanksgiving Day",
    "2073-12-25": "Christmas Day",
    "2074-01-01": "New Year's Day",
    "2074-01-15": "Martin Luther King Jr. Day",
    "2074-02-19": "Washington's Birthday",
    "2074-05-28": "Memorial Day",
    "2074-06-19": "Juneteenth National Independence Day",
    "2074-07-04": "Independence Day",
    "2074-09-03": "Labor Day",
    "2074-10-08": "Columbus Day",
    "2074-11-11": "Veterans Day",
    "2074-11-12": "Veterans Day (observed)",
    "2074-11-22": "Thanksgiving Day",
    "2074-12-25": "Christmas Day",
    "2075-01-01": "New Year's Day",
    "2075-01-21": "Martin Luther King Jr. Day",
    "2075-02-18": "Washington's Birthday",
    "2075-05-27": "Memorial Day",
    "2075-06-19": "Juneteenth National Independence Day",
    "2075-07-04": "Independence Day",
    "2075-09-02": "Labor Day",
    "2075-10-14": "Columbus Day",
    "2075-11-11": "Veterans Day",
    "2075-11-28": "Thanksgiving Day",
    "2075-12-25": "Christmas Day",
    "2076-01-01": "New Year's Day",
    "2076-01-20": "Martin Luther King Jr. Day",
    "2076-02-17": "Washington's Birthday",
    "2076-05-25": "Memorial Day",
    "2076-06-19": "Juneteenth National Independence Day",
    "2076-07-03": "Independence Day (observed)",
    "2076-07-04": "Independence Day",
    "2076-09-07": "Labor Day",
    "2076-10-12": "Columbus Day",
    "2076-11-11": "Veterans Day",
    "2076-11-26": "Thanksgiving Day",
    "2076-12-25": "Christmas Day",
    "2077-01-01": "New Year's Day",
    "2077-01-18": "Martin Luther King Jr. Day",
    "2077-02-15": "Washington's Birthday",
    "2077-05-31": "Memorial Day",
    "2077-06-18": "Juneteenth National Independence Day (observed)",
    "2077-06-19": "Juneteenth National Independence Day",
    "2077-07-04": "Independence Day",
    "2077-07-05": "Independence Day (observed)",
    "2077-09-06": "Labor Day",
    "2077-10-11": "Columbus Day",
    "2077-11-11": "Veterans Day",
    "2077-11-25": "Thanksgiving Day",
    "2077-12-24": "Christmas Day (observed)",
    "2077-12-25": "Christmas Day",
    "2077-12-31": "New Year's Day (observed)",
    "2078-01-01": "New Year's Day",
    "2078-01-17": "Martin Luther King Jr. Day",
    "2078-02-21": "Washington's Birthday",
    "2078-05-30": "Memorial Day",
    "2078-06-19": "Juneteenth National Independence Day",
    "2078-06-20": "Juneteenth National Independence Day (observed)",
    "2078-07-04": "Independence Day",
    "2078-09-05": "Labor Day",
    "2078-10-10": "Columbus Day",
    "2078-11-11": "Veterans Day",
    "2078-11-24": "Thanksgiving Day",
    "2078-12-25": "Christmas Day",
    "2078-12-26": "Christmas Day (observed)",
    "2079-01-01": "New Year's Day",
    "2079-01-02": "New Year's Day (observed)",
    "2079-01-16": "Martin Luther King Jr. Day",
    "2079-02-20": "Washington's Birthday",
    "2079-05-29": "Memorial Day",
    "2079-06-19": "Juneteenth National Independence Day",
    "2079-07-04": "Independence Day",
    "2079-09-04": "Labor Day",
    "2079-10-09": "Columbus Day",
    "2079-11-10": "Veterans Day (observed)",
    "2079-11-11": "Veterans Day",
    "2079-11-23": "Thanksgiving Day",
    "2079-12-25": "Christmas Day",
    "2080-01-01": "New Year's Day",
    "2080-01-15": "Martin Luther King Jr. Day",
    "2080-02-19": "Washington's Birthday",
    "2080-05-27": "Memorial Day",
    "2080-06-19": "Juneteenth National Independence Day",
    "2080-07-04": "Independence Day",
    "2080-09-02": "Labor Day",
    "2080-10-14": "Columbus Day",
    "2080-11-11": "Veterans Day",
    "2080-11-28": "Thanksgiving Day",
    "2080-12-25": "Christmas Day",
    "2081-01-01": "New Year's Day",
    "2081-01-20": "Martin Luther King Jr. Day",
    "2081-02-17": "Washington's Birthday",
    "2081-05-26": "Memorial Day",
    "2081-06-19": "Juneteenth National Independence Day",
    "2081-07-04": "Independence Day",
    "2081-09-01": "Labor Day",
    "2081-10-13": "Columbus Day",
    "2081-11-11": "Veterans Day",
    "2081-11-27": "Thanksgiving Day",
    "2081-12-25": "Christmas Day",
    "2082-01-01": "New Year's Day",
    "2082-01-19": "Martin Luther King Jr. Day",
    "2082-02-16": "Washington's Birthday",
    "2082-05-25": "Memorial Day",
    "2082-06-19": "Juneteenth National Independence Day",
    "2082-07-03": "Independence Day (observed)",
    "2082-07-04": "Independence Day",
    "2082-09-07": "Labor Day",
    "2082-10-12": "Columbus Day",
    "2082-11-11": "Veterans Day",
    "2082-11-26": "Thanksgiving Day",
    "2082-12-25": "Christmas Day",
    "2083-01-01": "New Year's Day",
    "2083-01-18": "Martin Luther King Jr. Day",
    "2083-02-15": "Washington's Birthday",
    "2083-05-31": "Memorial Day",
    "2083-06-18": "Juneteenth National Independence Day (observed)",
    "2083-06-19": "Juneteenth National Independence Day",
    "2083-07-04": "Independence Day",
    "2083-07-05": "Independence Day (observed)",
    "2083-09-06": "Labor Day",
    "2083-10-11": "Columbus Day",
    "2083-11-11": "Veterans Day",
    "2083-11-25": "Thanksgiving Day",
    "2083-12-24": "Christmas Day (observed)",
    "2083-12-25": "Christmas Day",
    "2083-12-31": "New Year's Day (observed)",
    "2084-01-01": "New Year's Day",
    "2084-01-17": "Martin Luther King Jr. Day",
    "2084-02-21": "Washington's Birthday",
    "2084-05-29": "Memorial Day",
    "2084-06-19": "Juneteenth National Independence Day",
    "2084-07-04": "Independence Day",
    "2084-09-04": "Labor Day",
    "2084-10-09": "Columbus Day",
    "2084-11-10": "Veterans Day (observed)",
    "2084-11-11": "Veterans Day",
    "2084-11-23": "Thanksgiving Day",
    "2084-12-25": "Christmas Day",
    "2085-01-01": "New Year's Day",
    "2085-01-15": "Martin Luther King Jr. Day",
    "2085-02-19": "Washington's Birthday",
    "2085-05-28": "Memorial Day",
    "2085-06-19": "Juneteenth National Independence Day",
    "2085-07-04": "Independence Day",
    "2085-09-03": "Labor Day",
    "2085-10-08": "Columbus Day",
    "2085-11-11": "Veterans Day",
    "2085-11-12": "Veterans Day (observed)",
    "2085-11-22": "Thanksgiving Day",
    "2085-12-25": "Christmas Day",
    "2086-01-01": "New Year's Day",
    "2086-01-21": "Martin Luther King Jr. Day",
    "2086-02-18": "Washington's Birthday",
    "2086-05-27": "Memorial Day",
    "2086-06-19": "Juneteenth National Independence Day",
    "2086-07-04": "Independence Day",
    "2086-09-02": "Labor Day",
    "2086-10-14": "Columbus Day",
    "2086-11-11": "Veterans Day",
    "2086-11-28": "Thanksgiving Day",
    "2086-12-25": "Christmas Day",
    "2087-01-01": "New Year's Day",
    "2087-01-20": "Martin Luther King Jr. Day",
    "2087-02-17": "Washington's Birthday",
    "2087-05-26": "Memorial Day",
    "2087-06-19": "Juneteenth National Independence Day",
    "2087-07-04": "Independence Day",
    "2087-09-01": "Labor Day",
    "2087-10-13": "Columbus Day",
    "2087-11-11": "Veterans Day",
    "2087-11-27": "Thanksgiving Day",
    "2087-12-25": "Christmas Day",
    "2088-01-01": "New Year's Day",
    "2088-01-19": "Martin Luther King Jr. Day",
    "2088-02-16": "Washington's Birthday",
    "2088-05-31": "Memorial Day",
    "2088-06-18": "Juneteenth National Independence Day (observed)",
    "2088-06-19": "Juneteenth National Independence Day",
    "2088-07-04": "Independence Day",
    "2088-07-05": "Independence Day (observed)",
    "2088-09-06": "Labor Day",
    "2088-10-11": "Columbus Day",
    "2088-11-11": "Veterans Day",
    "2088-11-25": "Thanksgiving Day",
    "2088-12-24": "Christmas Day (observed)",
    "2088-12-25": "Christmas Day",
    "2088-12-31": "New Year's Day (observed)",
    "2089-01-01": "New Year's Day",
    "2089-01-17": "Martin Luther King Jr. Day",
    "2089-02-21": "Washington's Birthday",
    "2089-05-30": "Memorial Day",
    "2089-06-19": "Juneteenth National Independence Day",
    "2089-06-20": "Juneteenth National Independence Day (observed)",
    "2089-07-04": "Independence Day",
    "2089-09-05": "Labor Day",
    "2089-10-10": "Columbus Day",
    "2089-11-11": "Veterans Day",
    "2089-11-24": "Thanksgiving Day",
    "2089-12-25": "Christmas Day",
    "2089-12-26": "Christmas Day (observed)",
    "2090-01-01": "New Year's Day",
    "2090-01-02": "New Year's Day (observed)",
    "2090-01-16": "Martin Luther King Jr. Day",
    "2090-02-20": "Washington's Birthday",
    "2090-05-29": "Memorial Day",
    "2090-06-19": "Juneteenth National Independence Day",
    "2090-07-04": "Independence Day",
    "2090-09-04": "Labor Day",
    "2090-10-09": "Columbus Day",
    "2090-11-10": "Veterans Day (observed)",
    "2090-11-11": "Veterans Day",
    "2090-11-23": "Thanksgiving Day",
    "2090-12-25": "Christmas Day",
    "2091-01-01": "New Year's Day",
    "2091-01-15": "Martin Luther King Jr. Day",
    "2091-02-19": "Washington's Birthday",
    "2091-05-28": "Memorial Day",
    "2091-06-19": "Juneteenth National Independence Day",
    "2091-07-04": "Independence Day",
    "2091-09-03": "Labor Day",
    "2091-10-08": "Columbus Day",
    "2091-11-11": "Veterans Day",
    "2091-11-12": "Veterans Day (observed)",
    "2091-11-22": "Thanksgiving Day",
    "2091-12-25": "Christmas Day",
    "2092-01-01": "New Year's Day",
    "2092-01-21": "Martin Luther King Jr. Day",
    "2092-02-18": "Washington's Birthday",
    "2092-05-26": "Memorial Day",
    "2092-06-19": "Juneteenth National Independence Day",
    "2092-07-04": "Independence Day",
    "2092-09-01": "Labor Day",
    "2092-10-13": "Columbus Day",
    "2092-11-11": "Veterans Day",
    "2092-11-27": "Thanksgiving Day",
    "2092-12-25": "Christmas Day",
    "2093-01-01": "New Year's Day",
    "2093-01-19": "Martin Luther King Jr. Day",
    "2093-02-16": "Washington's Birthday",
    "2093-05-25": "Memorial Day",
    "2093-06-19": "Juneteenth National Independence Day",
    "2093-07-03": "Independence Day (observed)",
    "2093-07-04": "Independence Day",
    "2093-09-07": "Labor Day",
    "2093-10-12": "Columbus Day",
    "2093-11-11": "Veterans Day",
    "2093-11-26": "Thanksgiving Day",
    "2093-12-25": "Christmas Day",
    "2094-01-01": "New Year's Day",
    "2094-01-18": "Martin Luther King Jr. Day",
    "2094-02-15": "Washington's Birthday",
    "2094-05-31": "Memorial Day",
    "2094-06-18": "Juneteenth National Independence Day (observed)",
    "2094-06-19": "Juneteenth National Independence Day",
    "2094-07-04": "Independence Day",
    "2094-07-05": "Independence Day (observed)",
    "2094-09-06": "Labor Day",
    "2094-10-11": "Columbus Day",
    "2094-11-11": "Veterans Day",
    "2094-11-25": "Thanksgiving Day",
    "2094-12-24": "Christmas Day (observed)",
    "2094-12-25": "Christmas Day",
    "2094-12-31": "New Year's Day (observed)",
    "2095-01-01": "New Year's Day",
    "2095-01-17": "Martin Luther King Jr. Day",
    "2095-02-21": "Washington's Birthday",
    "2095-05-30": "Memorial Day",
    "2095-06-19": "Juneteenth National Independence Day",
    "2095-06-20": "Juneteenth National Independence Day (observed)",
    "2095-07-04": "Independence Day",
    "2095-09-05": "Labor Day",
    "2095-10-10": "Columbus Day",
    "2095-11-11": "Veterans Day",
    "2095-11-24": "Thanksgiving Day",
    "2095-12-25": "Christmas Day",
    "2095-12-26": "Christmas Day (observed)",
    "2096-01-01": "New Year's Day",
    "2096-01-02": "New Year's Day (observed)",
    "2096-01-16": "Martin Luther King Jr. Day",
    "2096-02-20": "Washington's Birthday",
    "2096-05-28": "Memorial Day",
    "2096-06-19": "Juneteenth National Independence Day",
    "2096-07-04": "Independence Day",
    "2096-09-03": "Labor Day",
    "2096-10-08": "Columbus Day",
    "2096-11-11": "Veterans Day",
    "2096-11-12": "Veterans Day (observed)",
    "2096-11-22": "Thanksgiving Day",
    "2096-12-25": "Christmas Day",
    "2097-01-01": "New Year's Day",
    "2097-01-21": "Martin Luther King Jr. Day",
    "2097-02-18": "Washington's Birthday",
    "2097-05-27": "Memorial Day",
    "2097-06-19": "Juneteenth National Independence Day",
    "2097-07-04": "Independence Day",
    "2097-09-02": "Labor Day",
    "2097-10-14": "Columbus Day",
    "2097-11-11": "Veterans Day",
    "2097-11-28": "Thanksgiving Day",
    "2097-12-25": "Christmas Day",
    "2098-01-01": "New Year's Day",
    "2098-01-20": "Martin Luther King Jr. Day",
    "2098-02-17": "Washington's Birthday",
    "2098-05-26": "Memorial Day",
    "2098-06-19": "Juneteenth National Independence Day",
    "2098-07-04": "Independence Day",
    "2098-09-01": "Labor Day",
    "2098-10-13": "Columbus Day",
    "2098-11-11": "Veterans Day",
    "2098-11-27": "Thanksgiving Day",
    "2098-12-25": "Christmas Day",
    "2099-01-01": "New Year's Day",
    "2099-01-19": "Martin Luther King Jr. Day",
    "2099-02-16": "Washington's Birthday",
    "2099-05-25": "Memorial Day",
    "2099-06-19": "Juneteenth National Independence Day",
    "2099-07-03": "Independence Day (observed)",
    "2099-07-04": "Independence Day",
    "2099-09-07": "Labor Day",
    "2099-10-12": "Columbus Day",
    "2099-11-11": "Veterans Day",
    "2099-11-26": "Thanksgiving Day",
    "2099-12-25": "Christmas Day",
    "2100-01-01": "New Year's Day",
    "2100-01-18": "Martin Luther King Jr. Day",
    "2100-02-15": "Washington's Birthday",
    "2100-05-31": "Memorial Day",
    "2100-06-18": "Juneteenth National Independence Day (observed)",
    "2100-06-19": "Juneteenth National Independence Day",
    "2100-07-04": "Independence Day",
    "2100-07-05": "Independence Day (observed)",
    "2100-09-06": "Labor Day",
    "2100-10-11": "Columbus Day",
    "2100-11-11": "Veterans Day",
    "2100-11-25": "Thanksgiving Day",
    "2100-12-24": "Christmas Day (observed)",
    "2100-12-25": "Christmas Day",
    "2100-12-31": "New Year's Day (observed)"
  },
  "holiday_watch": [
    {
      "name": "New Year's Day",
      "date": "2024-01-01",
      "fixed": true
    },
    {
      "name": "Martin Luther King Jr. Day",
      "date": "2024-01-15",
      "fixed": false
    },
    {
      "name": "Washington's Birthday",
      "date": "2024-02-19",
      "fixed": false
    },
    {
      "name": "Memorial Day",
      "date": "2024-05-27",
      "fixed": false
    },
    {
      "name": "Juneteenth National Independence Day",
      "date": "2024-06-19",
      "fixed": true
    },
    {
      "name": "Independence Day",
      "date": "2024-07-04",
      "fixed": true
    },
    {
      "name": "Labor Day",
      "date": "2024-09-02",
      "fixed": false
    },
    {
      "name": "Columbus Day",
      "date": "2024-10-14",
      "fixed": false
    },
    {
      "name": "Veterans Day",
      "date": "2024-11-11",
      "fixed": true
    },
    {
      "name": "Thanksgiving Day",
      "date": "2024-11-28",
      "fixed": false
    },
    {
      "name": "Christmas Day",
      "date": "2024-12-25",
      "fixed": true
    },
    {
      "name": "New Year's Day",
      "date": "2025-01-01",
      "fixed": true
    },
    {
      "name": "Martin Luther King Jr. Day",
      "date": "2025-01-20",
      "fixed": false
    },
    {
      "name": "Washington's Birthday",
      "date": "2025-02-17",
      "fixed": false
    },
    {
      "name": "Memorial Day",
      "date": "2025-05-26",
      "fixed": false
    },
    {
      "name": "Juneteenth National Independence Day",
      "date": "2025-06-19",
      "fixed": true
    },
    {
      "name": "Independence Day",
      "date": "2025-07-04",
      "fixed": true
    },
    {
      "name": "Labor Day",
      "date": "2025-09-01",
      "fixed": false
    },
    {
      "name": "Columbus Day",
      "date": "2025-10-13",
      "fixed": false
    },
    {
      "name": "Veterans Day",
      "date": "2025-11-11",
      "fixed": true
    },
    {
      "name": "Thanksgiving Day",
      "date": "2025-11-27",
      "fixed": false
    },
    {
      "name": "Christmas Day",
      "date": "2025-12-25",
      "fixed": true
    }
  ],
  "holiday_events": [
    {
      "table": "dim_promotion",
      "column": "promotion_name",
      "label": "Presidents Day Furniture Sale ",
      "year": 2024,
      "label_rest": "",
      "holiday": "Washington's Birthday",
      "holiday_date": "2024-02-19",
      "start": "2024-02-16",
      "end": "2024-02-19"
    },
    {
      "table": "dim_promotion",
      "column": "promotion_name",
      "label": "Memorial Day Sale ",
      "year": 2024,
      "label_rest": "",
      "holiday": "Memorial Day",
      "holiday_date": "2024-05-27",
      "start": "2024-05-17",
      "end": "2024-05-27"
    },
    {
      "table": "dim_promotion",
      "column": "promotion_name",
      "label": "Labor Day Sale ",
      "year": 2024,
      "label_rest": "",
      "holiday": "Labor Day",
      "holiday_date": "2024-09-02",
      "start": "2024-08-28",
      "end": "2024-09-02"
    },
    {
      "table": "dim_promotion",
      "column": "promotion_name",
      "label": "Black Friday Week Sale ",
      "year": 2024,
      "label_rest": "",
      "holiday": "Thanksgiving Day",
      "holiday_date": "2024-11-28",
      "start": "2024-11-27",
      "end": "2024-12-03"
    },
    {
      "table": "dim_promotion",
      "column": "promotion_name",
      "label": "Presidents Day Furniture Sale ",
      "year": 2025,
      "label_rest": "",
      "holiday": "Washington's Birthday",
      "holiday_date": "2025-02-17",
      "start": "2025-02-14",
      "end": "2025-02-17"
    },
    {
      "table": "dim_promotion",
      "column": "promotion_name",
      "label": "Memorial Day Sale ",
      "year": 2025,
      "label_rest": "",
      "holiday": "Memorial Day",
      "holiday_date": "2025-05-26",
      "start": "2025-05-16",
      "end": "2025-05-26"
    },
    {
      "table": "dim_promotion",
      "column": "promotion_name",
      "label": "Labor Day Sale ",
      "year": 2025,
      "label_rest": "",
      "holiday": "Labor Day",
      "holiday_date": "2025-09-01",
      "start": "2025-08-27",
      "end": "2025-09-01"
    },
    {
      "table": "dim_promotion",
      "column": "promotion_name",
      "label": "Black Friday Week Sale ",
      "year": 2025,
      "label_rest": "",
      "holiday": "Thanksgiving Day",
      "holiday_date": "2025-11-27",
      "start": "2025-11-26",
      "end": "2025-12-02"
    }
  ],
  "anchor": {
    "table": "fact_order",
    "column": "order_date",
    "shipped_max": "2025-12-31",
    "offset_days": 0
  },
  "window": {
    "start": "2024-01-01"
  },
  "csv_types": {
    "dim_date": {
      "date": "Date",
      "date_key": "Int32",
      "year": "Int32",
      "month_num": "Int32",
      "month_name": "String",
      "quarter_num": "Int32",
      "week_num": "Int32",
      "day": "Int32",
      "day_of_week": "Int32",
      "day_name": "String",
      "day_short": "String",
      "day_of_year": "Int32",
      "is_weekend": "Boolean",
      "is_weekday": "Boolean",
      "month_year_id": "Int32",
      "month_year_label": "String",
      "month_start_date": "Date",
      "quarter_year_id": "Int32",
      "quarter_year_label": "String",
      "week_year_id": "Int32",
      "week_year_label": "String",
      "fiscal_year": "Int32",
      "fiscal_quarter": "Int32",
      "fiscal_month": "Int32",
      "fiscal_year_label": "String",
      "fiscal_period_sort": "Int32",
      "fiscal_period_label": "String",
      "fiscal_quarter_sort": "Int32",
      "fiscal_quarter_label": "String",
      "fiscal_month_name": "String",
      "fiscal_week_year": "Int32",
      "fiscal_week": "Int32",
      "fiscal_week_sort": "Int32",
      "fiscal_week_label": "String",
      "retail_period": "Int32",
      "retail_period_name": "String",
      "retail_quarter": "Int32",
      "retail_period_sort": "Int32",
      "retail_period_label": "String",
      "is_week_53": "Boolean",
      "us_holiday_name": "String",
      "is_us_holiday": "Boolean",
      "showrooms_closed_flag": "Boolean",
      "retail_season": "String",
      "retail_season_sort": "Int32",
      "in_analysis_window_flag": "Boolean",
      "promotion_id": "Int32",
      "promotion_event_name": "String",
      "promotion_event_sort": "Int32",
      "promotion_type": "String",
      "promotion_day_flag": "Boolean",
      "promotion_phase": "String",
      "promotion_phase_sort": "Int32",
      "phase_promotion_id": "Int32",
      "phase_event_name": "String",
      "phase_event_sort": "Int32",
      "days_from_event_start": "Int32",
      "phase_event_label": "String",
      "phase_event_year": "Int32"
    },
    "dim_region": {
      "region_id": "Int32",
      "region_name": "String",
      "distribution_center_id": "Int32",
      "linehaul_days": "Int32",
      "distribution_center_name": "String"
    },
    "dim_distribution_center": {
      "distribution_center_id": "Int32",
      "distribution_center_code": "String",
      "distribution_center_name": "String",
      "city": "String",
      "state": "String",
      "opened_date": "Date",
      "warehouse_square_feet": "Int32",
      "regions_served": "String"
    },
    "dim_store": {
      "store_id": "Int32",
      "store_code": "String",
      "store_name": "String",
      "city": "String",
      "state": "String",
      "region_id": "Int32",
      "region_name": "String",
      "store_format": "String",
      "selling_square_feet": "Int32",
      "center_type": "String",
      "open_date": "Date",
      "close_date": "Date",
      "comp_start_date": "Date",
      "lifecycle_stage": "String",
      "lifecycle_stage_sort": "Int32",
      "market_weight": "Float64",
      "sales_tax_rate": "Float64",
      "fallback_store_id": "Int32",
      "weekday_open_hour": "Int32",
      "weekday_close_hour": "Int32",
      "saturday_open_hour": "Int32",
      "saturday_close_hour": "Int32",
      "sunday_open_hour": "Int32",
      "sunday_close_hour": "Int32",
      "by_appointment_flag": "Boolean",
      "distribution_center_id": "Int32"
    },
    "dim_channel": {
      "channel_id": "Int32",
      "channel_name": "String",
      "channel_type": "String",
      "launch_year": "Int32",
      "channel_description": "String"
    },
    "dim_traffic_source": {
      "traffic_source": "String",
      "traffic_source_sort": "Int32",
      "source_channel_name": "String",
      "paid_media_flag": "Boolean",
      "paid_or_organic": "String",
      "channel_group": "String",
      "traffic_source_description": "String"
    },
    "dim_carrier": {
      "carrier_id": "Int32",
      "carrier_name": "String",
      "service_level": "String",
      "carrier_type": "String",
      "contracted_cost_per_stop": "Float64",
      "contract_damage_allowance_pct": "Float64"
    },
    "dim_return_reason": {
      "return_reason_id": "Int32",
      "return_reason": "String",
      "reason_group": "String",
      "fault_party": "String",
      "restocking_fee_applies_flag": "Boolean"
    },
    "dim_supplier": {
      "supplier_id": "Int32",
      "supplier_code": "String",
      "supplier_name": "String",
      "country": "String",
      "sourcing_region": "String",
      "specialty": "String",
      "standard_lead_time_days": "Int32",
      "on_time_rate": "Float64",
      "quality_score": "Float64",
      "vendor_since_year": "Int32"
    },
    "dim_category": {
      "category_id": "Int32",
      "category_name": "String",
      "department_name": "String",
      "department_sort": "Int32",
      "furniture_flag": "Boolean",
      "default_delivery_class": "String",
      "return_propensity_index": "Float64",
      "fragility_index": "Float64"
    },
    "dim_product": {
      "product_id": "Int32",
      "sku": "String",
      "product_name": "String",
      "category_id": "Int32",
      "category_name": "String",
      "department_name": "String",
      "department_sort": "Int32",
      "collection_name": "String",
      "design_style": "String",
      "primary_material": "String",
      "color_name": "String",
      "scent_name": "String",
      "comfort_level": "String",
      "comfort_level_sort": "Int32",
      "size_label": "String",
      "size_sort": "Int32",
      "price_tier": "String",
      "price_tier_sort": "Int32",
      "list_price": "Float64",
      "unit_cost": "Float64",
      "list_margin_pct": "Float64",
      "supplier_id": "Int32",
      "delivery_class": "String",
      "made_to_order_flag": "Boolean",
      "service_level_target": "Float64",
      "weight_class": "String",
      "weight_class_sort": "Int32",
      "assembly_required_flag": "Boolean",
      "launch_date": "Date",
      "discontinued_date": "Date",
      "current_list_price": "Float64",
      "list_price_change_date": "Date",
      "current_unit_cost": "Float64",
      "unit_cost_change_date": "Date",
      "planned_discontinued_date": "Date",
      "clearance_start_date": "Date",
      "lifecycle_stage": "String",
      "lifecycle_stage_sort": "Int32",
      "popularity_weight": "Float64"
    },
    "dim_promotion": {
      "promotion_id": "Int32",
      "promotion_code": "String",
      "promotion_name": "String",
      "promotion_type": "String",
      "start_date": "Date",
      "end_date": "Date",
      "headline_discount_pct": "Float64",
      "eligible_departments": "String",
      "channel_scope": "String",
      "minimum_spend_amount": "Float64",
      "planned_traffic_lift": "Float64",
      "duration_days": "Int32"
    },
    "dim_associate": {
      "associate_id": "Int32",
      "employee_number": "String",
      "associate_name": "String",
      "job_title": "String",
      "store_id": "Int32",
      "assignment_code": "String",
      "team_name": "String",
      "hire_date": "Date",
      "termination_date": "Date",
      "termination_reason": "String",
      "employment_type": "String",
      "scheduled_weekly_hours": "Int32",
      "commission_rate": "Float64",
      "selling_role_flag": "Boolean"
    },
    "dim_customer": {
      "customer_id": "Int32",
      "customer_type": "String",
      "acquisition_channel_id": "Int32",
      "customer_since_date": "Date",
      "acquisition_channel": "String",
      "home_store_id": "Int32",
      "home_region_id": "Int32",
      "home_region_name": "String",
      "home_city": "String",
      "home_state": "String",
      "distance_to_showroom_band": "String",
      "distance_band_sort": "Int32",
      "home_setting": "String",
      "age_band": "String",
      "homeowner_status": "String",
      "circle_member_flag": "Boolean",
      "circle_enrolled_date": "Date",
      "email_opt_in_flag": "Boolean",
      "orders_in_window": "Int32",
      "first_order_date_in_window": "Date",
      "last_order_date_in_window": "Date",
      "net_sales_in_window": "Float64",
      "trailing_12m_net_sales": "Float64",
      "circle_tier": "String",
      "circle_tier_sort": "Int32",
      "customer_lifecycle_segment": "String",
      "customer_lifecycle_segment_sort": "Int32"
    },
    "fact_order": {
      "order_id": "Int32",
      "customer_id": "Int32",
      "customer_type": "String",
      "channel_id": "Int32",
      "store_id": "Int32",
      "attributed_store_id": "Int32",
      "order_date": "Date",
      "first_order_flag": "Boolean",
      "traffic_source": "String",
      "promotion_id": "Int32",
      "order_hour_of_day": "Int32",
      "basket_type": "String",
      "associate_id": "Int32",
      "payment_method": "String",
      "design_service_flag": "Boolean",
      "sales_tax_rate": "Float64",
      "line_count": "Int32",
      "units": "Int32",
      "gross_sales_amount": "Float64",
      "discount_amount": "Float64",
      "written_sales_amount": "Float64",
      "merchandise_cost_amount": "Float64",
      "delivery_fee_amount": "Float64",
      "sales_tax_amount": "Float64",
      "order_total_amount": "Float64",
      "refund_amount": "Float64",
      "net_sales_amount": "Float64",
      "open_line_count": "Int32",
      "returned_line_count": "Int32",
      "returned_units": "Int32",
      "order_status": "String",
      "order_status_sort": "Int32"
    },
    "fact_order_line": {
      "order_line_id": "Int32",
      "order_id": "Int32",
      "order_date": "Date",
      "sales_month": "Date",
      "customer_id": "Int32",
      "customer_type": "String",
      "channel_id": "Int32",
      "store_id": "Int32",
      "attributed_store_id": "Int32",
      "traffic_source": "String",
      "first_order_flag": "Boolean",
      "associate_id": "Int32",
      "design_service_flag": "Boolean",
      "basket_type": "String",
      "order_hour_of_day": "Int32",
      "product_id": "Int32",
      "line_number": "Int32",
      "category_name": "String",
      "department_name": "String",
      "list_price": "Float64",
      "unit_cost": "Float64",
      "delivery_class": "String",
      "made_to_order_flag": "Boolean",
      "department_sort": "Int32",
      "quantity": "Int32",
      "gross_sales_amount": "Float64",
      "discount_pct": "Float64",
      "discount_type": "String",
      "unit_selling_price": "Float64",
      "discount_amount": "Float64",
      "written_sales_amount": "Float64",
      "cost_amount": "Float64",
      "merchandise_margin_amount": "Float64",
      "final_sale_flag": "Boolean",
      "fulfillment_method": "String",
      "delivery_id": "Int64",
      "distribution_center_id": "Int32",
      "carrier_id": "Int32",
      "promised_date": "Date",
      "backorder_flag": "Boolean",
      "backorder_receipt_date": "Date",
      "backorder_wait_days": "Int32",
      "dispatch_date": "Date",
      "ready_for_pickup_date": "Date",
      "fulfilled_date": "Date",
      "arrived_damaged_flag": "Boolean",
      "payment_method": "String",
      "delivery_fee_amount": "Float64",
      "promotion_id": "Int32",
      "customer_market_store_id": "Int32",
      "sales_tax_rate": "Float64",
      "returned_quantity": "Int32",
      "refund_amount": "Float64",
      "net_sales_amount": "Float64",
      "line_status": "String",
      "line_status_sort": "Int32"
    },
    "fact_delivery": {
      "delivery_id": "Int64",
      "order_id": "Int32",
      "customer_id": "Int32",
      "order_date": "Date",
      "channel_id": "Int32",
      "attributed_store_id": "Int32",
      "fulfillment_method": "String",
      "made_to_order_flag": "Boolean",
      "delivery_type": "String",
      "distribution_center_id": "Int32",
      "carrier_id": "Int32",
      "promised_date": "Date",
      "dispatch_date": "Date",
      "delivered_date": "Date",
      "ready_for_pickup_date": "Date",
      "pickup_store_id": "Int32",
      "delivery_status": "String",
      "delivery_status_sort": "Int32",
      "days_order_to_delivery": "Int32",
      "days_late": "Int32",
      "on_time_flag": "Boolean",
      "line_count": "Int32",
      "units": "Int32",
      "merchandise_value": "Float64",
      "delivery_fee_amount": "Float64",
      "damaged_line_count": "Int32",
      "backordered_line_count": "Int32",
      "carrier_cost_amount": "Float64",
      "survey_rating": "Int32"
    },
    "fact_return": {
      "return_id": "Int32",
      "pre_window_order_flag": "Boolean",
      "order_line_id": "Int32",
      "order_id": "Int32",
      "customer_id": "Int32",
      "order_date": "Date",
      "channel_id": "Int32",
      "attributed_store_id": "Int32",
      "product_id": "Int32",
      "return_reason_id": "Int32",
      "return_request_date": "Date",
      "days_since_delivery": "Int32",
      "return_window_days": "Int32",
      "fault_party": "String",
      "return_quantity": "Int32",
      "return_merchandise_amount": "Float64",
      "restocking_fee_amount": "Float64",
      "return_method": "String",
      "return_store_id": "Int32",
      "receiving_distribution_center_id": "Int32",
      "received_date": "Date",
      "refund_date": "Date",
      "return_status": "String",
      "return_status_sort": "Int32",
      "refund_amount": "Float64",
      "disposition": "String",
      "recovery_amount": "Float64"
    },
    "fact_store_traffic_daily": {
      "store_traffic_id": "Int32",
      "store_id": "Int32",
      "date": "Date",
      "store_format": "String",
      "trading_hours": "Float64",
      "transactions": "Int32",
      "design_service_orders": "Int32",
      "units_sold": "Int32",
      "written_sales_amount": "Float64",
      "visitors": "Int32",
      "conversion_rate": "Float64",
      "average_order_value": "Float64"
    },
    "fact_web_traffic_daily": {
      "web_traffic_id": "Int32",
      "date": "Date",
      "channel_id": "Int32",
      "traffic_source": "String",
      "orders": "Int32",
      "new_customer_orders": "Int32",
      "written_sales_amount": "Float64",
      "sessions": "Int32",
      "product_view_sessions": "Int32",
      "add_to_cart_sessions": "Int32",
      "checkout_sessions": "Int32",
      "marketing_spend": "Float64"
    },
    "fact_inventory_monthly": {
      "inventory_snapshot_id": "Int32",
      "product_id": "Int32",
      "distribution_center_id": "Int32",
      "snapshot_month": "Date",
      "unit_cost": "Float64",
      "supplier_lead_time_days": "Int32",
      "service_level_target": "Float64",
      "launch_month_flag": "Boolean",
      "clearance_flag": "Boolean",
      "target_cover_weeks": "Float64",
      "units_shipped": "Int32",
      "units_returned_to_stock": "Int32",
      "units_backordered": "Int32",
      "units_received_for_backorders": "Int32",
      "safety_stock_units": "Int32",
      "supplier_shortfall_flag": "Boolean",
      "beginning_on_hand_units": "Int32",
      "receipt_units": "Int32",
      "units_liquidated": "Int32",
      "ending_on_hand_units": "Int32",
      "units_allocated": "Int32",
      "available_units": "Int32",
      "ending_inventory_cost": "Float64",
      "forecast_next_month_units": "Float64",
      "weeks_of_supply": "Float64",
      "stock_position": "String",
      "stock_position_sort": "Int32"
    },
    "fact_sales_plan_monthly": {
      "plan_id": "Int32",
      "store_id": "Int32",
      "plan_month": "Date",
      "region_id": "Int32",
      "partial_month_flag": "Boolean",
      "comp_store_flag": "Boolean",
      "trading_days": "Int32",
      "showroom_sales_amount": "Float64",
      "remote_sales_amount": "Float64",
      "actual_sales_amount": "Float64",
      "prior_year_sales_amount": "Float64",
      "plan_sales_amount": "Float64",
      "variance_amount": "Float64",
      "variance_pct": "Float64"
    }
  },
  "kit_tables": [
    "dim_associate",
    "dim_carrier",
    "dim_category",
    "dim_channel",
    "dim_customer",
    "dim_date",
    "dim_distribution_center",
    "dim_product",
    "dim_promotion",
    "dim_region",
    "dim_return_reason",
    "dim_store",
    "dim_supplier",
    "dim_traffic_source",
    "fact_delivery",
    "fact_inventory_monthly",
    "fact_order",
    "fact_order_line",
    "fact_return",
    "fact_sales_plan_monthly",
    "fact_store_traffic_daily",
    "fact_web_traffic_daily"
  ]
}
""")


DATA_DIR: Path | None = None  # the one folder this run reads and rewrites (set by main)


def _search_roots() -> list[Path]:
    """Where the script looks for the data when --data is not given: cwd, its own folder, the one above."""
    here = Path(__file__).resolve().parent
    roots: list[Path] = []
    for root in (Path.cwd().resolve(), here, here.parent):
        if root not in roots:
            roots.append(root)
    return roots


def _holds_kit_files(folder: Path) -> bool:
    return folder.is_dir() and any(
        (folder / f"{table['name']}{suffix}").exists() for table in CONFIG["tables"] for suffix in (".parquet", ".csv")
    )


def _kit_folders(root: Path) -> list[Path]:
    """The folders at or just below ``root`` (its parquet/ and csv/ subfolders) that hold kit files."""
    found: list[Path] = []
    for folder in (root, root / "parquet", root / "csv"):
        if _holds_kit_files(folder) and folder.resolve() not in found:
            found.append(folder.resolve())
    return found


def _resolve_data_dir(explicit: str | None) -> Path | None:
    """The single folder of data this run works on, or exit with a plain reason.

    A run never touches two copies of the kit. Each copy has its own offset
    from the shipped dates and its own calendar, so shifting a second copy
    with the first one's offset and calendar breaks its joins. With --data the
    folder is the one named (or its only parquet/ or csv/ subfolder). Without
    it, the candidates are the current folder, the script's folder and the
    folder above it, and exactly one of them may hold kit files.
    """
    if explicit is not None:
        folder = Path(explicit).expanduser().resolve()
        if not folder.is_dir():
            sys.exit(f"--data {explicit}: no such folder. No files were changed.")
        found = _kit_folders(folder)
        if not found:
            sys.exit(f"--data {folder}: no kit data files in that folder. No files were changed.")
        if len(found) > 1:
            listed = "\n  ".join(str(path) for path in found)
            sys.exit(
                f"--data {folder} holds more than one copy of the kit:\n  {listed}\n"
                "No files were changed. Pass the one folder to shift with --data."
            )
        return found[0]
    found: list[Path] = []
    for root in _search_roots():
        for folder in _kit_folders(root):
            if folder not in found:
                found.append(folder)
    if not found:
        return None
    if len(found) > 1:
        commands = "\n  ".join(_command_for(folder) for folder in found)
        sys.exit(
            "More than one folder of kit data files is in reach of this script:\n"
            + "".join(f"  {path}\n" for path in found)
            + "No files were changed. The script shifts one folder per run, so name the copy to shift with "
            "--data. Leave your original download as it is and shift the working copy. Run one of these:\n"
            f"  {commands}"
        )
    return found[0]


def _backup_dir(folder: Path) -> Path:
    """Where --backup copies the files: a folder beside the data folder, never inside it.

    Inside the data folder, a tool that reads every file in a folder and its
    subfolders (a Power BI Folder source, a combine-files step) would read the
    backup as a second copy of every table.
    """
    return folder.parent / f"{folder.name}-pre-shift-backup"


def _kit_data_files(folder: Path) -> list[Path]:
    """Every data file of the kit in a folder: all tables, also those a shift leaves alone."""
    names = sorted(CONFIG.get("kit_tables") or {table["name"] for table in CONFIG["tables"]})
    return [
        path for name in names for path in (folder / f"{name}.parquet", folder / f"{name}.csv") if path.exists()
    ]


def _make_backup(folder: Path, changing: set[str]) -> tuple[Path, dict]:
    """Copy the data folder's files into the backup folder before any file is replaced.

    A new backup is a copy of every data file, the tables the shift leaves alone
    included, so the backup folder opens as a complete kit (point Power BI or a
    script at it to compare before and after) and restoring is one copy back.
    A backup folder that already holds kit files is the way back to the dates
    from before the first backed-up shift, so no file in it is replaced. A table
    the shift does not change is added if it is missing (it holds the same rows
    whenever it is copied); a changing table that is missing is not added,
    because its copy would hold this run's dates, and the report names it.
    """
    backup_dir = _backup_dir(folder)
    files = _kit_data_files(folder)
    earlier = backup_dir.exists() and any((backup_dir / path.name).exists() for path in files)
    backup_dir.mkdir(exist_ok=True)
    copied: list[str] = []
    missing: list[str] = []
    for path in files:
        target = backup_dir / path.name
        if target.exists():
            continue
        if earlier and path.name in changing:
            missing.append(path.name)
            continue
        shutil.copy2(path, target)
        copied.append(path.name)
    return backup_dir, {"earlier": earlier, "copied": copied, "missing": missing, "files": len(files)}


def _backup_report(backup_dir: Path, outcome: dict) -> list[str]:
    beside = (
        "beside the data folder and not inside it, so a tool that reads every file in the data folder "
        "(a Power BI Folder source, say) never sees two copies"
    )
    if not outcome["earlier"]:
        count = len(outcome["copied"])
        return [
            f"A copy of every data file from before this shift ({count} {'file' if count == 1 else 'files'}) "
            f"is in {backup_dir}, {beside}. To go back to those dates, copy the files from it over the "
            "files in the data folder."
        ]
    lines = [
        f"Your earlier backup in {backup_dir} is unchanged and still holds the dates from before your first "
        "shift with --backup. To go back to those dates, copy its files over the files in the data folder."
    ]
    if outcome["copied"]:
        lines.append(
            "It lacked " + ", ".join(outcome["copied"]) + ", which no shift changes, so "
            + ("that file was" if len(outcome["copied"]) == 1 else "those files were")
            + " added to make it complete."
        )
    if outcome["missing"]:
        lines.append(
            "It has no copy of " + ", ".join(outcome["missing"]) + ". A copy made now would hold this "
            "run's dates, so none was made: take "
            + ("that file" if len(outcome["missing"]) == 1 else "those files")
            + " from your original download if you restore."
        )
    return lines


def _quoted(text: str) -> str:
    """One command-line word, quoted when it holds a space or a shell character, in a way every shell reads."""
    if text and not any(char in text for char in " \t\"'&|<>;()$`"):
        return text
    return '"' + text.replace('"', '\\"') + '"'


def _command_for(folder: Path) -> str:
    """The command the buyer ran, with the same script path and options, plus --data for this folder."""
    options: list[str] = []
    skip = False
    for word in sys.argv[1:]:
        if skip:
            skip = False
            continue
        if word == "--data":
            skip = True
            continue
        if word.startswith("--data="):
            continue
        options.append(word)
    words = ["python", sys.argv[0], "--data", str(folder)] + options
    return " ".join(_quoted(word) for word in words)


def _data_dir() -> Path | None:
    global DATA_DIR
    if DATA_DIR is None:
        DATA_DIR = _resolve_data_dir(None)
    return DATA_DIR


def _find_files(table: str) -> list[Path]:
    folder = _data_dir()
    if folder is None:
        return []
    return [path for path in (folder / f"{table}.parquet", folder / f"{table}.csv") if path.exists()]


def _read(path: Path) -> pl.DataFrame:
    if path.suffix == ".parquet":
        # Read through a file handle, not the path: a path read may memory-map
        # the file, and Windows then refuses the in-place rewrite (os error
        # 1224) partway through the run.
        with open(path, "rb") as handle:
            return pl.read_parquet(handle)
    # The kit's own column types: quick, and a column that is empty in its
    # first rows still reads as a number or a date.
    types = CONFIG.get("csv_types", {}).get(path.stem, {})
    return pl.read_csv(path, schema_overrides={name: getattr(pl, dtype) for name, dtype in types.items()})


def _days(count: int) -> str:
    return f"{count} day" if abs(count) == 1 else f"{count} days"


def _write_tmp(df: pl.DataFrame, path: Path) -> Path:
    # Write the shifted table to a sibling temp file; main() swaps every temp
    # file in only once all of them are written. Parquet keeps the codec the
    # kit shipped with, so every file in the folder stays alike.
    tmp = path.with_name(path.name + ".shift-tmp")
    if path.suffix == ".parquet":
        df.write_parquet(tmp, compression=CONFIG.get("parquet_compression", "snappy"))
    else:
        df.write_csv(tmp)
    return tmp


def _as_date(df: pl.DataFrame, column: str, *, datetime_col: bool = False) -> pl.DataFrame:
    """Ensure a configured date column is typed as Date/Datetime (CSV reads may leave strings)."""
    dtype = df.schema[column]
    if datetime_col:
        if dtype == pl.Utf8:
            return df.with_columns(pl.col(column).str.strptime(pl.Datetime))
        return df
    if dtype == pl.Utf8:
        return df.with_columns(pl.col(column).str.strptime(pl.Date, "%Y-%m-%d"))
    if dtype == pl.Datetime:
        return df
    return df


def _shift_expr(column: str, months: int, days: int) -> pl.Expr:
    expr = pl.col(column)
    if months:
        expr = expr.dt.offset_by(f"{months}mo")
    if days:
        expr = expr.dt.offset_by(f"{days}d")
    return expr


def _shift_date(value: date, months: int, days: int) -> date:
    """Shift one date with the same calendar arithmetic as the date columns."""
    series = pl.Series("v", [value], dtype=pl.Date)
    if months:
        series = series.dt.offset_by(f"{months}mo")
    if days:
        series = series.dt.offset_by(f"{days}d")
    return series[0]


def edge_periods(start: date, end: date) -> list[str]:
    """Name the partial years and months at the edges of a data window, with their days.

    The generated Python script carries this function verbatim, so the README
    example and the script's own report say the same thing.
    """
    import calendar as calendar_module

    def month_days(day: date) -> int:
        return calendar_module.monthrange(day.year, day.month)[1]

    def days_of_data(count: int) -> str:
        return f"{count} day of data" if count == 1 else f"{count} days of data"

    notes: list[str] = []
    if (start.month, start.day) != (1, 1):
        days = (min(end, date(start.year, 12, 31)) - start).days + 1
        notes.append(f"{start.year} holds {days_of_data(days)}, from {start.isoformat()}")
    if start.day != 1:
        days = (min(end, start.replace(day=month_days(start))) - start).days + 1
        notes.append(f"{start.strftime('%B %Y')} holds {days} of its {month_days(start)} days")
    if end.day != month_days(end) and (end.year, end.month) != (start.year, start.month):
        notes.append(f"{end.strftime('%B %Y')} holds {end.day} of its {month_days(end)} days")
    if (end.month, end.day) != (12, 31) and end.year != start.year:
        days = (end - date(end.year, 1, 1)).days + 1
        notes.append(f"{end.year} holds {days_of_data(days)}, to {end.isoformat()}")
    return notes


def holiday_moves(watch: list[dict], events: list[dict], holidays_by_day: dict[str, str], move) -> tuple[list, list]:
    """The holidays and named events in the data window that a shift moves off their holiday.

    ``watch`` lists every holiday in the shipped window ({"name", "date",
    "fixed"}), ``events`` every named event planned around one ({"holiday",
    "holiday_date", "start", "end", ...}), ``holidays_by_day`` the US holiday
    table and ``move`` the function that takes a shipped date to its new date.
    A holiday moves off when the day shipped as it is not the day the rebuilt
    calendar gives that holiday. ``gap`` is the days from the moved day to the
    holiday, so it is positive when the holiday now falls later.

    The generated Python script carries this function verbatim, so the README
    example and the script's own report say the same thing.
    """
    occurrences: dict[str, list[date]] = {}
    for day, name in holidays_by_day.items():
        occurrences.setdefault(name, []).append(date.fromisoformat(day))

    def landing(name: str, shipped: date):
        now = move(shipped)
        options = occurrences.get(name) or []
        if not options:
            return now, None, 0
        nearest = min(options, key=lambda day: (abs((day - now).days), day))
        gap = (nearest - now).days
        # Half a year or more away means the table has no such holiday that year.
        return now, nearest, gap if abs(gap) <= 183 else 0

    moved: list[dict] = []
    for item in watch:
        shipped = date.fromisoformat(item["date"])
        now, holiday, gap = landing(item["name"], shipped)
        if gap:
            moved.append(
                {"name": item["name"], "fixed": item["fixed"], "shipped": shipped, "now": now, "holiday": holiday, "gap": gap}
            )
    moved_events: list[dict] = []
    for event in events:
        now, holiday, gap = landing(event["holiday"], date.fromisoformat(event["holiday_date"]))
        if gap:
            moved_events.append(
                dict(
                    event,
                    start_now=move(date.fromisoformat(event["start"])),
                    end_now=move(date.fromisoformat(event["end"])),
                    holiday_now=holiday,
                    gap=gap,
                )
            )
    return moved, moved_events


def _holiday_drift_reason(months: int, days: int, lag: int | None) -> str:
    """Why holidays moved, measured on the whole move from the shipped dates (earlier shifts included)."""
    total = (lag or 0) + days
    if not months and total and total % YEAR_OF_WEEKS == 0:
        return (
            "No single shift keeps them all, because a shift in whole 52-week years drifts against the "
            "calendar by a day or two a year."
        )
    if months:
        span = f"{abs(months)} month{'' if abs(months) == 1 else 's'}" + (f" and {_days(abs(total))}" if total else "")
        if not total and months % 12 == 0:
            return (
                f"They moved because a shift of {span} keeps every date of the month but moves weekdays, so a "
                "holiday set as the nth or last weekday of its month now falls on another date."
            )
        return f"They moved because a shift of {span} moves every date against the calendar."
    years = _nearest_years(total)
    drift = total - years * YEAR_OF_WEEKS
    return (
        f"They moved because the dates now sit {_days(abs(total))} {'later' if total > 0 else 'earlier'} than "
        f"shipped, which is not a whole number of 52-week years: every date moved {_days(abs(drift))} "
        f"{'later' if drift > 0 else 'earlier'} in the calendar year"
        + (f" than a shift of {_year_count(years)} would put it." if years else ".")
    )


def _holiday_report(months: int, days: int, lag: int | None) -> list[str]:
    """Name the holidays and holiday events that this shift moves off their holiday."""
    watch = CONFIG.get("holiday_watch") or []
    if not watch:
        return []

    def move(day: date) -> date:
        return _shift_date(day + timedelta(days=lag or 0), months, days)

    moved, events = holiday_moves(watch, CONFIG.get("holiday_events") or [], CONFIG.get("holidays") or {}, move)
    if not moved:
        return [f"Holidays: all {len(watch)} holidays in the data window still fall on the days that were shipped as them."]

    def side(gap: int) -> str:
        return f"{_days(abs(gap))} {'later' if gap > 0 else 'earlier'}"

    lines = [
        f"Holidays: {len(watch) - len(moved)} of the {len(watch)} holidays in the data window still fall on the "
        f"days that were shipped as them. {_holiday_drift_reason(months, days, lag)} These moved:"
    ]
    for item in moved:
        if not item["fixed"]:
            lines.append(
                f"  {item['name']} {item['shipped'].year} was {item['shipped']}. That day is now {item['now']}, "
                f"and the rebuilt calendar has {item['name']} on {item['holiday']}, {side(item['gap'])}."
            )
    fixed = [item for item in moved if item["fixed"]]
    if fixed:
        lines.append(
            "  Fixed-date holidays keep their date, so the days shipped as them now sit beside them: "
            + "; ".join(f"{item['name']} {item['shipped'].year} is {side(item['gap'])}" for item in fixed)
            + "."
        )
    # The shipped year plus every whole year the names moved since shipping, so a second shift names the
    # events exactly as the files now do.
    years = _total_year_shift(months, days, lag)
    for event in events:
        label = event["label"] if event.get("year") is None else f"{event['label']}{event['year'] + years}{event['label_rest']}"
        lines.append(
            f"  Event {event['table']}.{event['column']} \"{label}\" now runs {event['start_now']} to "
            f"{event['end_now']}. It was planned around {event['holiday']}, which the rebuilt calendar puts on "
            f"{event['holiday_now']}, {side(event['gap'])} than the day the event was planned around."
        )
    return lines


def _shift_date_key(df: pl.DataFrame, column: str, months: int, days: int) -> pl.DataFrame:
    # Tolerant by design: values that are not plain YYYYMMDD dates (a 0 or
    # 99999999 sentinel, or a composite key with extra digits) pass through
    # unchanged, which keeps sentinel semantics and composite joins intact.
    original_dtype = df.schema[column]
    original = pl.col(column)
    parsed = original.cast(pl.Utf8).str.strptime(pl.Date, "%Y%m%d", strict=False)
    shifted = parsed
    if months:
        shifted = shifted.dt.offset_by(f"{months}mo")
    if days:
        shifted = shifted.dt.offset_by(f"{days}d")
    encoded = (
        shifted.dt.year().cast(pl.Int64) * 10000
        + shifted.dt.month().cast(pl.Int64) * 100
        + shifted.dt.day().cast(pl.Int64)
    ).cast(original_dtype)
    result = pl.when(parsed.is_null()).then(original).otherwise(encoded)
    return df.with_columns(result.alias(column))


def _eval_schema_expression(expr: str) -> pl.Expr:
    env = {"pl": pl, "col": pl.col, "True": True, "False": False, "None": None}
    result = eval(expr, {"__builtins__": {}}, env)  # expressions ship with the kit schema
    return result if isinstance(result, pl.Expr) else pl.lit(result)


def _fiscal_value(
    d: date, fiscal_field: str, fy_start_month: int, mode: str = "weeks_445", week_start: str = "sunday"
) -> int:
    fy_start = date(d.year if d.month >= fy_start_month else d.year - 1, fy_start_month, 1)
    days_into = (d - fy_start).days
    # FY is named by the calendar year it ends in: a January start ends in its own year.
    fiscal_year = fy_start.year + (1 if fy_start_month > 1 else 0)
    if fiscal_field == "fiscal_year":
        return fiscal_year
    if mode == "calendar_months":
        # Fiscal months are whole calendar months; weeks start on week_start and
        # week 1 holds the first day of the fiscal year.
        fiscal_month = (d.month - fy_start_month) % 12 + 1
        if fiscal_field == "fiscal_quarter":
            return (fiscal_month - 1) // 3 + 1
        if fiscal_field in ("fiscal_month", "fiscal_period"):
            return fiscal_month
        if fiscal_field == "fiscal_week":
            first_weekday = 6 if week_start == "sunday" else 0
            lead_days = (fy_start.weekday() - first_weekday) % 7
            return (days_into + lead_days) // 7 + 1
        raise ValueError(f"Unknown fiscal field {fiscal_field!r}")
    weeks_into = days_into // 7
    pattern = [4, 4, 5]
    fiscal_quarter, fiscal_period = 4, 12
    cumulative = 0
    done = False
    for quarter in range(4):
        for period_index, weeks_in_period in enumerate(pattern):
            if cumulative + weeks_in_period > weeks_into:
                fiscal_quarter = quarter + 1
                fiscal_period = quarter * 3 + period_index + 1
                done = True
                break
            cumulative += weeks_in_period
        if done:
            break
    if fiscal_field == "fiscal_quarter":
        return fiscal_quarter
    if fiscal_field in ("fiscal_month", "fiscal_period"):
        return fiscal_period
    if fiscal_field == "fiscal_week":
        return weeks_into + 1
    raise ValueError(f"Unknown fiscal field {fiscal_field!r}")


SPINE_MIN = "__shift_spine_min"
SPINE_MAX = "__shift_spine_max"


def _calendar_bounds(df: pl.DataFrame, calendar: dict, months: int, days: int, lag: int | None) -> tuple[date, date]:
    """Where the shipped spine lands after this shift.

    The shipped first and last day move by the days the files moved already
    (lag) and then by this shift. Without that record the file's own spine is used.
    """
    shipped = calendar.get("shipped_bounds")
    if shipped and lag is not None:
        low, high = (date.fromisoformat(value) + timedelta(days=lag) for value in shipped)
    else:
        low, high = df[calendar["date_column"]].min(), df[calendar["date_column"]].max()
    return _shift_date(low, months, days), _shift_date(high, months, days)


def _fill_lookup(df: pl.DataFrame, column: dict, months: int, days: int, lag: int | None) -> pl.DataFrame:
    """Fill a calendar column from another table as this run shifts it (a promotion name whose year moved)."""
    spec = column["lookup"]
    paths = _find_files(spec["table"])
    if not paths:
        sys.exit(
            f"{spec['table']} was not found beside the calendar, and the calendar column {column['name']} is "
            "looked up from it. No files were changed."
        )
    ref = _read(paths[0])
    plain = next((t for t in CONFIG["tables"] if t["name"] == spec["table"] and t.get("kind") == "plain"), None)
    if plain is not None:
        ref = _shift_plain(ref, plain, months, days, lag)
    key = "__shift_lookup_key"
    ref = (
        ref.select(pl.col(spec["ref_key"]).alias(key), pl.col(spec["ref_value"]).alias(column["name"]))
        .drop_nulls(key)
        .unique(key, keep="first", maintain_order=True)
        .with_columns(pl.col(key).cast(df.schema[spec["fk_column"]]))
    )
    df = df.drop([name for name in [column["name"]] if name in df.columns])
    return (
        df.with_row_index("__shift_row")
        .join(ref, left_on=spec["fk_column"], right_on=key, how="left")
        .sort("__shift_row")
        .drop("__shift_row")
    )


def _rebuild_calendar(df: pl.DataFrame, calendar: dict, months: int, days: int, lag: int | None) -> pl.DataFrame:
    spine = calendar["date_column"]
    original_dtypes = dict(df.schema)
    column_order = df.columns
    df = _as_date(df, spine)
    low, high = _calendar_bounds(df, calendar, months, days, lag)
    if calendar.get("whole_years") and calendar.get("shipped_bounds") and lag is not None:
        # Whole calendar years around the shifted spine, so a year slicer never
        # shows a year that holds only a few days of the calendar.
        df = pl.DataFrame(
            {spine: pl.date_range(date(low.year, 1, 1), date(high.year, 12, 31), "1d", eager=True)}
        )
    else:
        df = df.with_columns(_shift_expr(spine, months, days).alias(spine))
    df = df.with_columns(pl.lit(low).alias(SPINE_MIN), pl.lit(high).alias(SPINE_MAX))

    holidays_by_day = CONFIG.get("holidays", {})
    for column in calendar["columns"]:
        name, kind = column["name"], column["kind"]
        if kind == "spine":
            continue
        if kind == "expression":
            df = df.with_columns(_eval_schema_expression(column["expr"]).alias(name))
        elif kind == "fiscal":
            values = [
                _fiscal_value(
                    d,
                    column["fiscal_field"],
                    column["fy_start_month"],
                    column.get("fiscal_mode", "weeks_445"),
                    column.get("week_start", "sunday"),
                )
                for d in df[spine].to_list()
            ]
            df = df.with_columns(pl.Series(name, values))
        elif kind == "holiday":
            spine_days = [d.isoformat() for d in df[spine].to_list()]
            missing_years = sorted(
                {day[:4] for day in spine_days} - {day[:4] for day in holidays_by_day}
            )
            if missing_years:
                sys.exit(
                    f"Shifted dates reach year(s) {', '.join(missing_years)}, outside the "
                    "holiday table packaged with this kit. Use a smaller shift."
                )
            if column["holiday_output"] == "holiday_name":
                values = [holidays_by_day.get(day) for day in spine_days]
                df = df.with_columns(pl.Series(name, values, dtype=pl.Utf8))
            else:
                df = df.with_columns(pl.Series(name, [day in holidays_by_day for day in spine_days]))
        elif kind == "lookup":
            df = _fill_lookup(df, column, months, days, lag)
    df = df.drop(SPINE_MIN, SPINE_MAX)
    # Cast every rebuilt column back to its shipped dtype in ONE final pass.
    # The generator evaluates expressions at their natural dtypes and casts to
    # the declared dtypes only when the table is written; casting per column
    # here would let a later expression read a narrowed input (a Int16 year)
    # and silently wrap (2025*100+1 -> 5893).
    df = df.with_columns(
        [
            pl.col(column["name"]).cast(original_dtypes[column["name"]])
            for column in calendar["columns"]
            if column["kind"] != "spine" and column["name"] in original_dtypes
        ]
    )
    return df.select(column_order)


AVERAGE_MONTH_DAYS = 365.2425 / 12
YEAR_TOKEN = r"\b(?:19|20)\d{2}\b"
YEAR_TOKEN_GROUP = r"\b((?:19|20)\d{2})\b"
# A code's last digit run splits as prefix, year, the rest of the run and a
# letter suffix ("APP241" is "APP", "24", "1", ""; "CIRC24A" is "CIRC", "24", "", "A").
CODE_YEAR = {
    "code_yyyy": (r"^((?:.*\D)?)(\d{4})(\d*)([A-Za-z]*)$", 4),
    "code_yy": (r"^((?:.*\D)?)(\d{2})(\d*)([A-Za-z]*)$", 2),
}


def _shift_year_text(spec: dict, years: int) -> pl.Expr:
    """Move the year a name or code carries by whole years, the same move as a year column."""
    text = pl.col(spec["name"])
    form = spec.get("form", "year")
    if form == "year":
        token = text.str.extract(YEAR_TOKEN_GROUP, 1)
        moved = (token.cast(pl.Int64) + years).cast(pl.Utf8)
        return pl.when(token.is_null()).then(text).otherwise(text.str.replace(YEAR_TOKEN, moved))
    pattern, width = CODE_YEAR[form]
    lead = text.str.extract(pattern, 2)
    modulus = 10 ** width
    moved = (((lead.cast(pl.Int64) + years) % modulus + modulus) % modulus).cast(pl.Utf8).str.zfill(width)
    joined = pl.concat_str(
        [text.str.extract(pattern, 1), moved, text.str.extract(pattern, 3), text.str.extract(pattern, 4)]
    )
    return pl.when(lead.is_null()).then(text).otherwise(joined)


YEAR_OF_WEEKS = 364  # 52 weeks: a shift in these keeps weekdays and keeps most holiday peaks on their holiday


def _year_count(years: int) -> str:
    words = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
    count = words[abs(years)] if abs(years) < len(words) else str(abs(years))
    return f"{'minus ' if years < 0 else ''}{count} 52-week year{'' if abs(years) == 1 else 's'}"


def _nearest_years(days: int) -> int:
    """Whole 52-week years nearest a span of days (a half year rounds up, the same as the SQL script)."""
    return (days + YEAR_OF_WEEKS // 2) // YEAR_OF_WEEKS


def _half_up(value: float) -> int:
    """Round half up, the way DuckDB's round does, so both scripts agree on every shift."""
    return math.floor(value + 0.5)


def _month_column_shift(months: int, days: int, lag: int | None = 0) -> int:
    """Whole months that monthly columns move in this run.

    The month shift plus the day shift rounded to whole months, measured on the
    whole move since the files shipped (lag is the days earlier runs moved them),
    so two runs move a monthly column as far as one run of the same total would.
    """
    before = lag or 0
    return months + _half_up((before + days) / AVERAGE_MONTH_DAYS) - _half_up(before / AVERAGE_MONTH_DAYS)


def _total_year_shift(months: int, days: int, lag: int | None = 0) -> int:
    """Whole years that year columns and the years in names have moved since the files shipped, this run included."""
    return _half_up((months * AVERAGE_MONTH_DAYS + (lag or 0) + days) / 365.2425)


def _year_shift(months: int, days: int, lag: int | None = 0) -> int:
    """Whole years that this run moves year columns and names: the whole move's years less those already moved."""
    return _total_year_shift(months, days, lag) - _total_year_shift(0, 0, lag)


def _shift_plain(df: pl.DataFrame, table: dict, months: int, days: int, lag: int | None = 0) -> pl.DataFrame:
    original_dtypes = dict(df.schema)
    for column in table["date_columns"]:
        df = _as_date(df, column)
        df = df.with_columns(_shift_expr(column, months, days).alias(column))
    for column in table["datetime_columns"]:
        df = _as_date(df, column, datetime_col=True)
        df = df.with_columns(_shift_expr(column, months, days).alias(column))
    for column in table["date_key_columns"]:
        df = _shift_date_key(df, column, months, days)
    month_shift = _month_column_shift(months, days, lag)
    for spec in table.get("month_columns", []):
        name = spec["name"]
        df = _as_date(df, name)
        if spec.get("expr"):
            # Re-derive from the shifted daily date, keeping the shipped empty rows empty.
            derived = _eval_schema_expression(spec["expr"]).cast(pl.Date)
            df = df.with_columns(pl.when(pl.col(name).is_null()).then(None).otherwise(derived).alias(name))
            continue
        moved = pl.col(name).dt.month_start().dt.offset_by(f"{month_shift}mo")
        if spec["grain"] == "end":
            moved = moved.dt.month_end()
        df = df.with_columns(moved.alias(name))
    for key, month in table.get("month_date_keys", {}).items():
        # A key read off a month column names that month's day, so it is
        # re-encoded from the moved month and keeps joining the right calendar row.
        encoded = (
            pl.col(month).dt.year().cast(pl.Int64) * 10000
            + pl.col(month).dt.month().cast(pl.Int64) * 100
            + pl.col(month).dt.day().cast(pl.Int64)
        )
        df = df.with_columns(encoded.cast(original_dtypes[key]).alias(key))
    year_shift = _year_shift(months, days, lag)
    if year_shift:
        # Year columns, and the years that names and codes carry ("Spring Sale
        # 2024", "SPR24"), all move by the same whole years, so a name and its
        # code agree and two yearly events never share one name.
        for column in table.get("year_columns", []):
            df = df.with_columns((pl.col(column) + year_shift).cast(original_dtypes[column]))
        for spec in table.get("year_text_columns", []):
            df = df.with_columns(_shift_year_text(spec, year_shift).alias(spec["name"]))
    # Stored calendar readouts (cohort labels, seasons, model years) are
    # re-evaluated from their own schema expression so they match the shifted
    # dates exactly the way they matched the originals. Build-pass expressions
    # ran before the generator's final dtype cast, so they evaluate together at
    # natural dtypes and cast back in one batch; post-pass expressions ran
    # against the already-narrowed frame and cast one at a time, so they do
    # the same here.
    readouts = table.get("derived_readouts", [])
    build_pass = [r for r in readouts if r.get("phase", "expression") != "post"]
    post_pass = [r for r in readouts if r.get("phase", "expression") == "post"]
    for readout in build_pass:
        df = df.with_columns(_eval_schema_expression(readout["expr"]).alias(readout["name"]))
    df = df.with_columns(
        [
            pl.col(readout["name"]).cast(original_dtypes[readout["name"]])
            for readout in build_pass
            if readout["name"] in original_dtypes
        ]
    )
    for readout in post_pass:
        name = readout["name"]
        df = df.with_columns(_eval_schema_expression(readout["expr"]).alias(name))
        if name in original_dtypes:
            df = df.with_columns(pl.col(name).cast(original_dtypes[name]))
    return df


def _month_shift_collisions(months: int, days: int) -> list[str]:
    """Distinct dates that a month shift would collapse onto one shifted date.

    Calendar-month arithmetic clamps the day of month, so e.g. Jul 30 and
    Jul 31 both land on Feb 28 after a 7-month shift. On the daily calendar
    table that duplicates spine dates and changes every join against it, so
    the shift must be refused rather than applied.
    """
    problems: list[str] = []
    for table in CONFIG["tables"]:
        for path in _find_files(table["name"]):
            df = _read(path)
            if table.get("kind") == "calendar":
                date_cols = [table["date_column"]]
                datetime_cols: list[str] = []
                key_cols: list[str] = []
            else:
                date_cols = table.get("date_columns", [])
                datetime_cols = table.get("datetime_columns", [])
                key_cols = table.get("date_key_columns", [])
            for column in date_cols + datetime_cols:
                if column not in df.columns:
                    continue
                df = _as_date(df, column, datetime_col=column in datetime_cols)
                distinct = df.select(pl.col(column).drop_nulls().unique().alias("v"))
                clashes = (
                    distinct.with_columns(_shift_expr("v", months, days).alias("s"))
                    .group_by("s")
                    .agg(pl.col("v").sort().alias("vs"), pl.len().alias("n"))
                    .filter(pl.col("n") > 1)
                    .sort("s")
                )
                if clashes.height:
                    vs = clashes["vs"][0].to_list()
                    problems.append(
                        f"{path.name}: {column}: {vs[0]} and {vs[1]} would both become {clashes['s'][0]}"
                    )
            for column in key_cols:
                if column not in df.columns:
                    continue
                decoded = (
                    df.select(pl.col(column).drop_nulls().unique().alias("k"))
                    .with_columns(
                        pl.col("k").cast(pl.Utf8).str.strptime(pl.Date, "%Y%m%d", strict=False).alias("v")
                    )
                    .drop_nulls("v")
                )
                clashes = (
                    decoded.with_columns(_shift_expr("v", months, days).alias("s"))
                    .group_by("s")
                    .agg(pl.col("k").sort().alias("ks"), pl.len().alias("n"))
                    .filter(pl.col("n") > 1)
                    .sort("s")
                )
                if clashes.height:
                    ks = clashes["ks"][0].to_list()
                    problems.append(
                        f"{path.name}: {column}: keys {ks[0]} and {ks[1]} would both encode the same shifted date"
                    )
            if len(problems) >= 5:
                return problems
    return problems


def _suggest_day_shift(months: int, days: int) -> str:
    current_max = _global_max_date()
    if current_max is None:
        return ""
    target = current_max
    if months:
        year = target.year + (target.month - 1 + months) // 12
        month = (target.month - 1 + months) % 12 + 1
        last_day = [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
                    31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1]
        target = date(year, month, min(target.day, last_day))
    target = target + timedelta(days=days)
    span = (target - current_max).days
    suggestion = round(span / 7) * 7
    if suggestion == 0:
        return ""
    return (
        f"For a similar span, try: python shift-dates.py --days {suggestion} "
        "(a multiple of 7 also keeps weekday patterns aligned)."
    )


def _date_range(df: pl.DataFrame, columns: list[str]) -> tuple[date | None, date | None]:
    lows, highs = [], []
    for column in columns:
        if column not in df.columns:
            continue
        series = df[column]
        if series.dtype == pl.Datetime:
            series = series.dt.date()
        if series.dtype != pl.Date:
            continue
        low, high = series.min(), series.max()
        if low is not None:
            lows.append(low)
        if high is not None:
            highs.append(high)
    return (min(lows) if lows else None, max(highs) if highs else None)


def _global_max_date() -> date | None:
    highs = []
    for table in CONFIG["tables"]:
        for path in _find_files(table["name"]):
            df = _read(path)
            columns = table.get("date_columns", []) + table.get("datetime_columns", [])
            if table.get("kind") == "calendar":
                columns = [table["date_column"]]
            for column in columns:
                if column in df.columns:
                    df = _as_date(df, column, datetime_col=column in table.get("datetime_columns", []))
            _, high = _date_range(df, columns)
            if high is not None:
                highs.append(high)
    return max(highs) if highs else None


def _anchor_current() -> date | None:
    """Latest value of the window-end column in the files as they are now."""
    anchor = CONFIG.get("anchor")
    if not anchor:
        return None
    for path in _find_files(anchor["table"]):
        df = _as_date(_read(path), anchor["column"])
        value = df[anchor["column"]].max()
        if value is not None:
            return value
    return None


def _files_lag() -> int | None:
    """Days the files moved since they shipped, from the window-end column."""
    anchor = CONFIG.get("anchor")
    current = _anchor_current()
    if not anchor or current is None:
        return None
    return (current - date.fromisoformat(anchor["shipped_max"])).days


def _window_end_now() -> date | None:
    anchor = CONFIG.get("anchor")
    current = _anchor_current()
    if anchor and current is not None:
        return current + timedelta(days=anchor["offset_days"])
    return _global_max_date()


STATE_NAME = ".shift-dates-state.json"
JOURNAL_NAME = ".shift-dates-journal.json"
TMP_SUFFIX = ".shift-tmp"


class _Parser(argparse.ArgumentParser):
    """Bad options end with one plain sentence and exit code 1, never a traceback."""

    def error(self, message: str) -> None:  # type: ignore[override]
        sys.exit(f"{message[0].upper()}{message[1:]}. No files were changed. See --help.")


def _whole_number(kind: str):
    def parse(text: str) -> int:
        try:
            return int(text)
        except ValueError:
            raise argparse.ArgumentTypeError(
                f"give {kind} as a whole number, for example {'364' if kind == '--days' else '12'} (got {text!r})"
            ) from None

    return parse


def _end_date(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"give the end date as a real date written YYYY-MM-DD, for example 2027-12-31 (got {text!r})"
        ) from None


def _data_dirs() -> list[Path]:
    folder = _data_dir()
    return [folder] if folder is not None else []


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_json(path: Path, payload: dict) -> None:
    tmp = path.with_name(path.name + TMP_SUFFIX)
    tmp.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _finish_interrupted_run() -> None:
    """Complete a run that stopped while it swapped its new files in, and clear half-written temp files.

    Every new file is written in full before the first one replaces an
    original, and a journal lists them. A journal left behind means the run
    stopped during the swap, so the swap is finished now and the folder holds
    one consistent set of dates again. Temp files without a journal come from
    a run that stopped before the swap; the originals were never touched.
    """
    for folder in _data_dirs():
        journal_path = folder / JOURNAL_NAME
        journal = _read_json(journal_path) if journal_path.exists() else {}
        for tmp_name, target_name in journal.get("swaps", []):
            tmp, target = folder / tmp_name, folder / target_name
            if tmp.exists():
                os.replace(tmp, target)
        if journal:
            _write_json(folder / STATE_NAME, {"marks": journal.get("marks", {})})
            journal_path.unlink()
            print(f"Finished an earlier shift that stopped while it replaced the files in {folder}.")
        leftovers = sorted(folder.glob(f"*{TMP_SUFFIX}"))
        for leftover in leftovers:
            leftover.unlink()
        if leftovers and not journal:
            print(
                f"Removed {len(leftovers)} unfinished temp file(s) from an earlier shift that stopped "
                f"before it changed any file in {folder}."
            )


def _read_column(path: Path, column: str) -> pl.Series:
    if path.suffix == ".parquet":
        with open(path, "rb") as handle:
            series = pl.read_parquet(handle, columns=[column])[column]
    else:
        dtype = CONFIG.get("csv_types", {}).get(path.stem, {}).get(column)
        overrides = {column: getattr(pl, dtype)} if dtype else None
        series = pl.read_csv(path, columns=[column], schema_overrides=overrides)[column]
    if series.dtype == pl.Utf8:
        series = series.str.strptime(pl.Date, "%Y-%m-%d", strict=False)
    if series.dtype == pl.Datetime:
        series = series.dt.date()
    return series


def _month_day_lag(shipped: date, current: date) -> tuple[int, int]:
    return ((current.year - shipped.year) * 12 + current.month - shipped.month, current.day - shipped.day)


def _offset_problems(lag: int | None) -> list[str]:
    """Tables whose dates sit at another offset from the shipped dates than the window-end column.

    Each table carries one mark: the shipped latest value of one of its dates.
    A table is in step when its mark moved by the same days as the window-end
    column, or by the same months and days (a month shift), or when it holds
    exactly the value the last completed run recorded for it. A monthly table
    moves by whole months, so it must sit within a month and a half of the
    window's move. Anything else means an earlier run stopped part way or some
    files were replaced, and shifting again would only move the gap along.
    """
    anchor = CONFIG.get("anchor")
    current_anchor = _anchor_current()
    if not anchor or lag is None or current_anchor is None:
        return []
    anchor_pair = _month_day_lag(date.fromisoformat(anchor["shipped_max"]), current_anchor)
    recorded: dict[str, str] = {}
    for folder in _data_dirs():
        for name, value in _read_json(folder / STATE_NAME).get("marks", {}).items():
            recorded[str(folder / name)] = value
    # The state file only vouches for the files while the window-end table is
    # still the one the last run wrote. A window-end table that was replaced
    # (by a copy from another download, say) makes every recorded mark stale.
    state_holds = True
    for table in CONFIG["tables"]:
        mark = table.get("mark")
        if table["name"] != anchor["table"] or not mark:
            continue
        for path in _find_files(table["name"]):
            value = _read_column(path, mark["column"]).max()
            if str(path) in recorded and (value is None or recorded[str(path)] != value.isoformat()):
                state_holds = False
    problems: list[str] = []
    for table in CONFIG["tables"]:
        mark = table.get("mark")
        if not mark:
            continue
        shipped = date.fromisoformat(mark["shipped"])
        for path in _find_files(table["name"]):
            current = _read_column(path, mark["column"]).max()
            if current is None or (state_holds and recorded.get(str(path)) == current.isoformat()):
                continue
            if mark["grain"] == "month":
                months = _month_day_lag(shipped, current)[0]
                if abs(months - lag / AVERAGE_MONTH_DAYS) <= 1.5:
                    continue
                moved = f"{months} months"
            else:
                if (current - shipped).days == lag or _month_day_lag(shipped, current) == anchor_pair:
                    continue
                moved = _days((current - shipped).days)
            problems.append(f"{path.name}: {mark['column']} moved {moved} (latest {current}, shipped {shipped})")
    return problems


def _marks_after(table: dict, df: pl.DataFrame) -> str | None:
    mark = table.get("mark")
    if not mark or mark["column"] not in df.columns:
        return None
    series = df[mark["column"]]
    if series.dtype == pl.Datetime:
        series = series.dt.date()
    value = series.max()
    return value.isoformat() if value is not None else None


def main() -> None:
    parser = _Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--days", type=_whole_number("--days"), default=0, help="whole days to shift (negative shifts backward)")
    parser.add_argument("--months", type=_whole_number("--months"), default=0, help="calendar months to shift (applied before days)")
    parser.add_argument("--end-date", type=_end_date, default=None, help="YYYY-MM-DD the data window should end near (whole 52-week years)")
    parser.add_argument("--nearest-week", action="store_true", help="with --end-date, round to whole weeks instead (seasonal peaks drift off their holidays)")
    parser.add_argument("--exact", action="store_true", help="with --end-date, land on that date exactly (weekdays move)")
    parser.add_argument("--dry-run", action="store_true", help="preview without writing")
    parser.add_argument(
        "--backup",
        action="store_true",
        help="first copy every data file to a <data folder>-pre-shift-backup folder beside the data folder",
    )
    parser.add_argument("--again", action="store_true", help="allow --days/--months on files that were already shifted")
    parser.add_argument("--data", metavar="DIR", default=None, help="the folder of data files to shift (only that folder changes)")
    args = parser.parse_args()
    global DATA_DIR
    DATA_DIR = _resolve_data_dir(args.data)
    if DATA_DIR is not None:
        print(f"Data folder: {DATA_DIR}")

    months, days = args.months, args.days
    anchor = CONFIG.get("anchor")
    if args.exact and not args.end_date:
        sys.exit("--exact only applies to --end-date.")
    if args.nearest_week and not args.end_date:
        sys.exit("--nearest-week only applies to --end-date.")
    if args.nearest_week and args.exact:
        sys.exit("Use either --nearest-week or --exact, not both.")
    if args.end_date and (months or days):
        sys.exit("Use either --end-date or --days/--months, not both.")
    if args.dry_run:
        if any((folder / JOURNAL_NAME).exists() for folder in _data_dirs()):
            sys.exit(
                "An earlier shift stopped while it replaced the files. Run the script once without --dry-run: "
                "it finishes that shift first, then applies yours."
            )
    else:
        _finish_interrupted_run()
    problems = _offset_problems(_files_lag())
    if problems:
        listed = "\n  ".join(problems)
        sys.exit(
            "The tables no longer sit at one offset from the dates they shipped with, so an earlier shift did "
            "not finish or some files were replaced:\n"
            f"  {listed}\n"
            f"The window-end column {anchor['table']}.{anchor['column']} moved {_days(_files_lag())}.\n"
            "No files were changed. Shifting now would carry the gap along. Restore the files from the "
            f"{_backup_dir(_data_dir()).name if _data_dir() else 'pre-shift-backup'} folder beside the data "
            "folder (if you used --backup) or from your original download, then shift again."
        )
    if args.end_date:
        if months or days:
            sys.exit("Use either --end-date or --days/--months, not both.")
        target = args.end_date
        window_end = _window_end_now()
        if window_end is None:
            sys.exit("No kit data files were found. Run the script from the folder that holds the data files.")
        exact_days = (target - window_end).days
        if args.exact:
            days = exact_days
        elif args.nearest_week:
            days = round(exact_days / 7) * 7
        else:
            days = _nearest_years(exact_days) * YEAR_OF_WEEKS
        landing = window_end + timedelta(days=days)
        print(f"The data window ends on {window_end}.")
        if not days:
            if landing == target:
                print("The data already ends on that date. No files were changed.")
            elif args.nearest_week:
                print(
                    f"The nearest end date that keeps every weekday is the current one, {window_end}. "
                    "No files were changed. Pass --exact to land on the date you gave."
                )
            else:
                print(
                    f"The nearest end date a whole number of 52-week years away is the current one, {window_end}. "
                    "No files were changed. Pass --nearest-week to land within 3 days of the date you gave "
                    "(seasonal peaks then move off their holidays), or --exact to land on it."
                )
            return
        if args.exact or landing == target:
            print(f"Shifting by {_days(days)}, so it ends on {landing}.")
        else:
            gap = (landing - target).days
            side = "before" if gap < 0 else "after"
            if args.nearest_week:
                unit = f"{days // 7} whole weeks"
                keeps = "every date keeps its weekday"
                other = "Pass --exact to end on that date exactly; weekdays then move."
            else:
                years = days // YEAR_OF_WEEKS
                unit = f"{days // 7} weeks, {_year_count(years)}"
                keeps = "every date keeps its weekday and most holiday peaks stay on their holiday"
                other = (
                    "Pass --nearest-week to end within 3 days of that date (seasonal peaks then move off "
                    "their holidays), or --exact to end on it exactly."
                    if abs(gap) > 3
                    else "Pass --exact to end on that date exactly; weekdays then move."
                )
            print(
                f"Shifting by {days} days ({unit}) so {keeps}. "
                f"The window now ends on {landing}, {_days(abs(gap))} {side} {target}. {other}"
            )
    if not months and not days:
        sys.exit("Nothing to do: pass --days, --months, or --end-date. See --help.")
    if months or days % 7:
        reason = (
            f"a {months}-month shift" if months else f"a {days}-day shift is not a whole number of weeks, so it"
        )
        print(
            f"Note: {reason} moves every date to another weekday. Weekday patterns (the busiest day, "
            "weekend traffic, Black Friday) will no longer sit on their usual days. "
            "A shift in whole weeks, such as --days 364 or --end-date without --exact, keeps them."
        )
    elif days % YEAR_OF_WEEKS:
        drift = days - _nearest_years(days) * YEAR_OF_WEEKS
        print(
            f"Note: {_days(days)} is not a whole number of 52-week years, so every seasonal peak and named "
            f"event (Black Friday, a Memorial Day sale) moves {_days(abs(drift))} "
            f"{'later' if drift > 0 else 'earlier'} against the holidays in the rebuilt calendar. "
            "A shift in whole 52-week years, such as --days 364 or --end-date without --nearest-week, keeps most "
            "of them on their holiday. The holidays that move are listed after the shift."
        )
    if anchor and not args.end_date and not args.again:
        current = _anchor_current()
        shipped = date.fromisoformat(anchor["shipped_max"])
        if current is not None and current != shipped:
            sys.exit(
                f"These files were shifted already: {anchor['table']}.{anchor['column']} ends on {current}, "
                f"and the kit shipped with {shipped}.\n"
                "No files were changed. Pass --again to shift them further, or use --end-date, "
                "which measures from the dates the files hold now."
            )

    if months:
        collisions = _month_shift_collisions(months, days)
        if collisions:
            listed = "\n  ".join(collisions)
            suggestion = _suggest_day_shift(months, days)
            sys.exit(
                f"A {months}-month shift would collapse distinct dates onto the same day\n"
                "(calendar-month arithmetic clamps day-of-month, e.g. Jul 31 + 7 months = Feb 28),\n"
                "which would duplicate calendar dates and change fact-to-calendar joins.\n"
                "No files were changed. Examples:\n"
                f"  {listed}\n"
                f"Use a day shift instead. {suggestion}"
            )

    lag = _files_lag()
    window_end_before = _window_end_now()
    shifted_any = False
    backup_dirs: dict[Path, dict] = {}
    # Every shifted file is written to a temp file beside the original first.
    # Only when all of them are written does the swap start, under a journal,
    # so a run that stops at any point leaves either the old set of files or
    # (after the next run finishes the swap) the new set, never a mix.
    pending: list[tuple[Path, Path]] = []
    marks: dict[Path, dict[str, str]] = {}
    # Ctrl-C, a closed terminal or a stop request is noted and acted on
    # between tables, never in the middle of writing or swapping a file.
    stop: list[int] = []
    handled = [signal.SIGINT, signal.SIGTERM] + ([signal.SIGHUP] if hasattr(signal, "SIGHUP") else [])
    previous = {signum: signal.signal(signum, lambda signum, frame: stop.append(signum)) for signum in handled}
    try:
        for table in CONFIG["tables"]:
            for path in _find_files(table["name"]):
                if stop:
                    raise KeyboardInterrupt
                df = _read(path)
                check_columns = (
                    [table["date_column"]]
                    if table.get("kind") == "calendar"
                    else table.get("date_columns", [])
                    + table.get("datetime_columns", [])
                    + [spec["name"] for spec in table.get("month_columns", [])]
                )
                for column in check_columns:
                    if column in df.columns:
                        df = _as_date(df, column, datetime_col=column in table.get("datetime_columns", []))
                # The range shown is the table's daily dates. A month-start column re-derived from a daily date
                # (a sales month) would show the table starting on the 1st of a month it barely touches, so
                # month columns are shown only for a table that has no daily date.
                month_names = [spec["name"] for spec in table.get("month_columns", [])]
                range_columns = [column for column in check_columns if column not in month_names] or check_columns
                before_low, before_high = _date_range(df, range_columns)
                if table.get("kind") == "calendar":
                    df = _rebuild_calendar(df, table, months, days, lag)
                else:
                    df = _shift_plain(df, table, months, days, lag)
                after_low, after_high = _date_range(df, range_columns)
                print(f"{path.name}: {before_low} .. {before_high}  ->  {after_low} .. {after_high}")
                if args.dry_run:
                    continue
                pending.append((path.with_name(path.name + TMP_SUFFIX), path))
                _write_tmp(df, path)
                mark = _marks_after(table, df)
                if mark is not None:
                    marks.setdefault(path.parent, {})[path.name] = mark
                del df
        if stop:
            raise KeyboardInterrupt
    except BaseException as error:
        # No original was touched: drop the temp files and stop.
        for tmp, _ in pending:
            tmp.unlink(missing_ok=True)
        if isinstance(error, KeyboardInterrupt):
            sys.exit("Stopped before any file was replaced. No files were changed.")
        raise

    try:
        if pending:
            if args.backup:
                for folder in {path.parent: None for _, path in pending}:
                    backup_dir, outcome = _make_backup(folder, {path.name for _, path in pending})
                    backup_dirs[backup_dir] = outcome
            folders: dict[Path, list[tuple[Path, Path]]] = {}
            for tmp, path in pending:
                folders.setdefault(path.parent, []).append((tmp, path))
            # The journal lists every swap, so if the machine stops during the
            # swap, the next run finishes it before doing anything else.
            for folder, swaps in folders.items():
                _write_json(
                    folder / JOURNAL_NAME,
                    {"swaps": [[tmp.name, path.name] for tmp, path in swaps], "marks": marks.get(folder, {})},
                )
            for tmp, path in pending:
                os.replace(tmp, path)
            for folder in folders:
                _write_json(folder / STATE_NAME, {"marks": marks.get(folder, {})})
                (folder / JOURNAL_NAME).unlink()
            shifted_any = True
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    kept_as_shipped = [
        f"{table['name']}.{name}"
        for table in CONFIG["tables"]
        for name in table.get("excluded_readouts", [])
    ]
    monthly_totals = [
        f"{table['name']}.{name}"
        for table in CONFIG["tables"]
        for name in table.get("monthly_rollups", [])
    ]
    window = CONFIG.get("window")
    if window and window_end_before is not None and lag is not None and (args.dry_run or shifted_any):
        start = _shift_date(date.fromisoformat(window["start"]) + timedelta(days=lag), months, days)
        end = _shift_date(window_end_before, months, days)
        print(f"The data window {'would run' if args.dry_run else 'now runs'} from {start} to {end}.")
        edges = edge_periods(start, end)
        if edges:
            print("Partial periods at the edges: " + "; ".join(edges) + ".")
    if lag is not None or not CONFIG.get("anchor"):
        if args.dry_run or shifted_any:
            for line in _holiday_report(months, days, lag):
                print(line)
    if args.dry_run:
        print("Dry run: no files were changed.")
    elif shifted_any:
        print("Done. Every date column, key, and calendar field was shifted together.")
    else:
        print("No kit data files were found. Run the script from the folder that holds the data files.")
    for backup_dir, outcome in backup_dirs.items():
        for line in _backup_report(backup_dir, outcome):
            print(line)
    if kept_as_shipped and (args.dry_run or shifted_any):
        count = len(kept_as_shipped)
        print(
            f"Note: {'1 derived column keeps its' if count == 1 else f'{count} derived columns keep their'} "
            "shipped values by design (see README-date-shift.md): " + ", ".join(kept_as_shipped)
        )
    if monthly_totals and days and (args.dry_run or shifted_any):
        print(
            "Note: a day shift moves a few days at each month edge into the next or previous month, but the "
            "monthly totals stored in the kit keep the sums of the shipped months. Rebuilt from the daily rows, "
            "they match on the shipped dates and after a whole-month shift, not after this one: "
            + ", ".join(monthly_totals)
        )
    month_keyed = [
        f"{table['name']}.{name}"
        for table in CONFIG["tables"]
        for name in table.get("month_keyed", [])
    ]
    if month_keyed and days and (args.dry_run or shifted_any):
        print(
            "Note: these columns tie a month that moved by whole months to a daily date that moved by days. "
            "A daily date within a few days of a month start now sits in the neighbouring month, so on those "
            "rows the stored value keeps its shipped month (see README-date-shift.md): "
            + ", ".join(month_keyed)
        )


if __name__ == "__main__":
    main()
