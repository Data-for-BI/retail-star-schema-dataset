"""Corvellan Home & Living starter script.

Run it from the folder that holds the data files (the unzipped download):
    python scripts/getting-started.py
Needs Python 3.10 or later and polars (pip install polars). It reads the Parquet
files when they are there, and the CSV files otherwise.
"""
from __future__ import annotations

from pathlib import Path

import polars as pl


SCRIPT_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
# Look in the current folder, then beside and inside the scripts/ folder, then in an output/ folder beside it,
# so the script finds the data wherever the download was unzipped.
SEARCH_ROOTS = [Path.cwd(), SCRIPT_DIR.parent, SCRIPT_DIR, SCRIPT_DIR.parent / "output"]


def format_cell(value: object, places: int = 2) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        return f"{value:,.{places}f}"
    return str(value)


def decimal_places(values: list[object]) -> int:
    """The places a column of numbers needs: as many as its most precise value, up to four.

    So whole dollars print with none, an average of days with one, money with two and a rate with four, and every
    value in a column lines up with the same number of places.
    """
    places = 0
    for value in values:
        if isinstance(value, float) and not isinstance(value, bool):
            text = f"{value:.4f}".rstrip("0")
            places = max(places, len(text.split(".")[1]) if "." in text else 0)
    return places


def print_table(df: pl.DataFrame, max_rows: int | None = 12) -> None:
    """Print a frame as a text table: the first max_rows rows, or every row when max_rows is None."""
    if df.is_empty():
        print("  (no rows)")
        return

    preview = df if max_rows is None else df.head(max_rows)
    columns = preview.columns
    rows = preview.to_dicts()
    places = {column: decimal_places([row[column] for row in rows]) for column in columns}
    formatted_rows = [[format_cell(row[column], places[column]) for column in columns] for row in rows]
    widths = [
        min(40, max(len(column), *(len(row[index]) for row in formatted_rows)))
        for index, column in enumerate(columns)
    ]

    def trim(text: str, width: int) -> str:
        if len(text) <= width:
            return text
        return text[: max(0, width - 3)] + "..."

    separator = "+-" + "-+-".join("-" * width for width in widths) + "-+"
    header = "| " + " | ".join(trim(column, widths[index]).ljust(widths[index]) for index, column in enumerate(columns)) + " |"

    print(separator)
    print(header)
    print(separator)
    for row in formatted_rows:
        print("| " + " | ".join(trim(value, widths[index]).ljust(widths[index]) for index, value in enumerate(row)) + " |")
    print(separator)
    hidden = df.height - preview.height
    if hidden:
        print(f"  ... {hidden:,} more {'row' if hidden == 1 else 'rows'}")


def load_table(name: str) -> pl.DataFrame:
    for root in SEARCH_ROOTS:
        for parquet_path in (root / f"{name}.parquet", root / "parquet" / f"{name}.parquet"):
            if parquet_path.exists():
                return pl.read_parquet(parquet_path)
        for csv_path in (root / f"{name}.csv", root / "csv" / f"{name}.csv"):
            if csv_path.exists():
                # Read with the kit's own column types (CSV_TYPES below), so the read is quick
                # and a key column that is empty in its first rows still reads as a number.
                return pl.read_csv(csv_path, schema_overrides=CSV_TYPES.get(name, {}))
    raise FileNotFoundError(
        f"Could not find {name}.parquet or {name}.csv. Run the script from the folder that holds the data files."
    )


# Column types of every table, from the kit's schemas.
# BEGIN CSV COLUMN TYPES (written by workflow/authoring/build_all.py from the schemas)
CSV_TYPES = {
    "dim_associate": {
        "associate_id": pl.Int32,
        "employee_number": pl.String,
        "associate_name": pl.String,
        "job_title": pl.String,
        "store_id": pl.Int32,
        "assignment_code": pl.String,
        "team_name": pl.String,
        "hire_date": pl.Date,
        "termination_date": pl.Date,
        "termination_reason": pl.String,
        "employment_type": pl.String,
        "scheduled_weekly_hours": pl.Int32,
        "commission_rate": pl.Float64,
        "selling_role_flag": pl.Boolean,
    },
    "dim_carrier": {
        "carrier_id": pl.Int32,
        "carrier_name": pl.String,
        "service_level": pl.String,
        "carrier_type": pl.String,
        "contracted_cost_per_stop": pl.Float64,
        "contract_damage_allowance_pct": pl.Float64,
    },
    "dim_category": {
        "category_id": pl.Int32,
        "category_name": pl.String,
        "department_name": pl.String,
        "department_sort": pl.Int32,
        "furniture_flag": pl.Boolean,
        "default_delivery_class": pl.String,
        "return_propensity_index": pl.Float64,
        "fragility_index": pl.Float64,
    },
    "dim_channel": {
        "channel_id": pl.Int32,
        "channel_name": pl.String,
        "channel_type": pl.String,
        "launch_year": pl.Int32,
        "channel_description": pl.String,
    },
    "dim_customer": {
        "customer_id": pl.Int32,
        "customer_type": pl.String,
        "acquisition_channel_id": pl.Int32,
        "customer_since_date": pl.Date,
        "acquisition_channel": pl.String,
        "home_store_id": pl.Int32,
        "home_region_id": pl.Int32,
        "home_region_name": pl.String,
        "home_city": pl.String,
        "home_state": pl.String,
        "distance_to_showroom_band": pl.String,
        "distance_band_sort": pl.Int32,
        "home_setting": pl.String,
        "age_band": pl.String,
        "homeowner_status": pl.String,
        "circle_member_flag": pl.Boolean,
        "circle_enrolled_date": pl.Date,
        "email_opt_in_flag": pl.Boolean,
        "orders_in_window": pl.Int32,
        "first_order_date_in_window": pl.Date,
        "last_order_date_in_window": pl.Date,
        "net_sales_in_window": pl.Float64,
        "trailing_12m_net_sales": pl.Float64,
        "circle_tier": pl.String,
        "circle_tier_sort": pl.Int32,
        "customer_lifecycle_segment": pl.String,
        "customer_lifecycle_segment_sort": pl.Int32,
    },
    "dim_date": {
        "date": pl.Date,
        "date_key": pl.Int32,
        "year": pl.Int32,
        "month_num": pl.Int32,
        "month_name": pl.String,
        "quarter_num": pl.Int32,
        "week_num": pl.Int32,
        "day": pl.Int32,
        "day_of_week": pl.Int32,
        "day_name": pl.String,
        "day_short": pl.String,
        "day_of_year": pl.Int32,
        "is_weekend": pl.Boolean,
        "is_weekday": pl.Boolean,
        "month_year_id": pl.Int32,
        "month_year_label": pl.String,
        "month_start_date": pl.Date,
        "quarter_year_id": pl.Int32,
        "quarter_year_label": pl.String,
        "week_year_id": pl.Int32,
        "week_year_label": pl.String,
        "fiscal_year": pl.Int32,
        "fiscal_quarter": pl.Int32,
        "fiscal_month": pl.Int32,
        "fiscal_year_label": pl.String,
        "fiscal_period_sort": pl.Int32,
        "fiscal_period_label": pl.String,
        "fiscal_quarter_sort": pl.Int32,
        "fiscal_quarter_label": pl.String,
        "fiscal_month_name": pl.String,
        "fiscal_week_year": pl.Int32,
        "fiscal_week": pl.Int32,
        "fiscal_week_sort": pl.Int32,
        "fiscal_week_label": pl.String,
        "retail_period": pl.Int32,
        "retail_period_name": pl.String,
        "retail_quarter": pl.Int32,
        "retail_period_sort": pl.Int32,
        "retail_period_label": pl.String,
        "is_week_53": pl.Boolean,
        "us_holiday_name": pl.String,
        "is_us_holiday": pl.Boolean,
        "showrooms_closed_flag": pl.Boolean,
        "retail_season": pl.String,
        "retail_season_sort": pl.Int32,
        "in_analysis_window_flag": pl.Boolean,
        "promotion_id": pl.Int32,
        "promotion_event_name": pl.String,
        "promotion_event_sort": pl.Int32,
        "promotion_type": pl.String,
        "promotion_day_flag": pl.Boolean,
        "promotion_phase": pl.String,
        "promotion_phase_sort": pl.Int32,
        "phase_promotion_id": pl.Int32,
        "phase_event_name": pl.String,
        "phase_event_sort": pl.Int32,
        "days_from_event_start": pl.Int32,
        "phase_event_label": pl.String,
        "phase_event_year": pl.Int32,
    },
    "dim_distribution_center": {
        "distribution_center_id": pl.Int32,
        "distribution_center_code": pl.String,
        "distribution_center_name": pl.String,
        "city": pl.String,
        "state": pl.String,
        "opened_date": pl.Date,
        "warehouse_square_feet": pl.Int32,
        "regions_served": pl.String,
    },
    "dim_product": {
        "product_id": pl.Int32,
        "sku": pl.String,
        "product_name": pl.String,
        "category_id": pl.Int32,
        "category_name": pl.String,
        "department_name": pl.String,
        "department_sort": pl.Int32,
        "collection_name": pl.String,
        "design_style": pl.String,
        "primary_material": pl.String,
        "color_name": pl.String,
        "scent_name": pl.String,
        "comfort_level": pl.String,
        "comfort_level_sort": pl.Int32,
        "size_label": pl.String,
        "size_sort": pl.Int32,
        "price_tier": pl.String,
        "price_tier_sort": pl.Int32,
        "list_price": pl.Float64,
        "unit_cost": pl.Float64,
        "list_margin_pct": pl.Float64,
        "supplier_id": pl.Int32,
        "delivery_class": pl.String,
        "made_to_order_flag": pl.Boolean,
        "service_level_target": pl.Float64,
        "weight_class": pl.String,
        "weight_class_sort": pl.Int32,
        "assembly_required_flag": pl.Boolean,
        "launch_date": pl.Date,
        "discontinued_date": pl.Date,
        "current_list_price": pl.Float64,
        "list_price_change_date": pl.Date,
        "current_unit_cost": pl.Float64,
        "unit_cost_change_date": pl.Date,
        "planned_discontinued_date": pl.Date,
        "clearance_start_date": pl.Date,
        "lifecycle_stage": pl.String,
        "lifecycle_stage_sort": pl.Int32,
        "popularity_weight": pl.Float64,
    },
    "dim_promotion": {
        "promotion_id": pl.Int32,
        "promotion_code": pl.String,
        "promotion_name": pl.String,
        "promotion_type": pl.String,
        "start_date": pl.Date,
        "end_date": pl.Date,
        "headline_discount_pct": pl.Float64,
        "eligible_departments": pl.String,
        "channel_scope": pl.String,
        "minimum_spend_amount": pl.Float64,
        "planned_traffic_lift": pl.Float64,
        "duration_days": pl.Int32,
    },
    "dim_region": {
        "region_id": pl.Int32,
        "region_name": pl.String,
        "distribution_center_id": pl.Int32,
        "linehaul_days": pl.Int32,
        "distribution_center_name": pl.String,
    },
    "dim_return_reason": {
        "return_reason_id": pl.Int32,
        "return_reason": pl.String,
        "reason_group": pl.String,
        "fault_party": pl.String,
        "restocking_fee_applies_flag": pl.Boolean,
    },
    "dim_store": {
        "store_id": pl.Int32,
        "store_code": pl.String,
        "store_name": pl.String,
        "city": pl.String,
        "state": pl.String,
        "region_id": pl.Int32,
        "region_name": pl.String,
        "store_format": pl.String,
        "selling_square_feet": pl.Int32,
        "center_type": pl.String,
        "open_date": pl.Date,
        "close_date": pl.Date,
        "comp_start_date": pl.Date,
        "lifecycle_stage": pl.String,
        "lifecycle_stage_sort": pl.Int32,
        "market_weight": pl.Float64,
        "sales_tax_rate": pl.Float64,
        "fallback_store_id": pl.Int32,
        "weekday_open_hour": pl.Int32,
        "weekday_close_hour": pl.Int32,
        "saturday_open_hour": pl.Int32,
        "saturday_close_hour": pl.Int32,
        "sunday_open_hour": pl.Int32,
        "sunday_close_hour": pl.Int32,
        "by_appointment_flag": pl.Boolean,
        "distribution_center_id": pl.Int32,
    },
    "dim_supplier": {
        "supplier_id": pl.Int32,
        "supplier_code": pl.String,
        "supplier_name": pl.String,
        "country": pl.String,
        "sourcing_region": pl.String,
        "specialty": pl.String,
        "standard_lead_time_days": pl.Int32,
        "on_time_rate": pl.Float64,
        "quality_score": pl.Float64,
        "vendor_since_year": pl.Int32,
    },
    "dim_traffic_source": {
        "traffic_source": pl.String,
        "traffic_source_sort": pl.Int32,
        "source_channel_name": pl.String,
        "paid_media_flag": pl.Boolean,
        "paid_or_organic": pl.String,
        "channel_group": pl.String,
        "traffic_source_description": pl.String,
    },
    "fact_delivery": {
        "delivery_id": pl.Int64,
        "order_id": pl.Int32,
        "customer_id": pl.Int32,
        "order_date": pl.Date,
        "channel_id": pl.Int32,
        "attributed_store_id": pl.Int32,
        "fulfillment_method": pl.String,
        "made_to_order_flag": pl.Boolean,
        "delivery_type": pl.String,
        "distribution_center_id": pl.Int32,
        "carrier_id": pl.Int32,
        "promised_date": pl.Date,
        "dispatch_date": pl.Date,
        "delivered_date": pl.Date,
        "ready_for_pickup_date": pl.Date,
        "pickup_store_id": pl.Int32,
        "delivery_status": pl.String,
        "delivery_status_sort": pl.Int32,
        "days_order_to_delivery": pl.Int32,
        "days_late": pl.Int32,
        "on_time_flag": pl.Boolean,
        "line_count": pl.Int32,
        "units": pl.Int32,
        "merchandise_value": pl.Float64,
        "delivery_fee_amount": pl.Float64,
        "damaged_line_count": pl.Int32,
        "backordered_line_count": pl.Int32,
        "carrier_cost_amount": pl.Float64,
        "survey_rating": pl.Int32,
    },
    "fact_inventory_monthly": {
        "inventory_snapshot_id": pl.Int32,
        "product_id": pl.Int32,
        "distribution_center_id": pl.Int32,
        "snapshot_month": pl.Date,
        "unit_cost": pl.Float64,
        "supplier_lead_time_days": pl.Int32,
        "service_level_target": pl.Float64,
        "launch_month_flag": pl.Boolean,
        "clearance_flag": pl.Boolean,
        "target_cover_weeks": pl.Float64,
        "units_shipped": pl.Int32,
        "units_returned_to_stock": pl.Int32,
        "units_backordered": pl.Int32,
        "units_received_for_backorders": pl.Int32,
        "safety_stock_units": pl.Int32,
        "supplier_shortfall_flag": pl.Boolean,
        "beginning_on_hand_units": pl.Int32,
        "receipt_units": pl.Int32,
        "units_liquidated": pl.Int32,
        "ending_on_hand_units": pl.Int32,
        "units_allocated": pl.Int32,
        "available_units": pl.Int32,
        "ending_inventory_cost": pl.Float64,
        "forecast_next_month_units": pl.Float64,
        "weeks_of_supply": pl.Float64,
        "stock_position": pl.String,
        "stock_position_sort": pl.Int32,
    },
    "fact_order": {
        "order_id": pl.Int32,
        "customer_id": pl.Int32,
        "customer_type": pl.String,
        "channel_id": pl.Int32,
        "store_id": pl.Int32,
        "attributed_store_id": pl.Int32,
        "order_date": pl.Date,
        "first_order_flag": pl.Boolean,
        "traffic_source": pl.String,
        "promotion_id": pl.Int32,
        "order_hour_of_day": pl.Int32,
        "basket_type": pl.String,
        "associate_id": pl.Int32,
        "payment_method": pl.String,
        "design_service_flag": pl.Boolean,
        "sales_tax_rate": pl.Float64,
        "line_count": pl.Int32,
        "units": pl.Int32,
        "gross_sales_amount": pl.Float64,
        "discount_amount": pl.Float64,
        "written_sales_amount": pl.Float64,
        "merchandise_cost_amount": pl.Float64,
        "delivery_fee_amount": pl.Float64,
        "sales_tax_amount": pl.Float64,
        "order_total_amount": pl.Float64,
        "refund_amount": pl.Float64,
        "net_sales_amount": pl.Float64,
        "open_line_count": pl.Int32,
        "returned_line_count": pl.Int32,
        "returned_units": pl.Int32,
        "order_status": pl.String,
        "order_status_sort": pl.Int32,
    },
    "fact_order_line": {
        "order_line_id": pl.Int32,
        "order_id": pl.Int32,
        "order_date": pl.Date,
        "sales_month": pl.Date,
        "customer_id": pl.Int32,
        "customer_type": pl.String,
        "channel_id": pl.Int32,
        "store_id": pl.Int32,
        "attributed_store_id": pl.Int32,
        "traffic_source": pl.String,
        "first_order_flag": pl.Boolean,
        "associate_id": pl.Int32,
        "design_service_flag": pl.Boolean,
        "basket_type": pl.String,
        "order_hour_of_day": pl.Int32,
        "product_id": pl.Int32,
        "line_number": pl.Int32,
        "category_name": pl.String,
        "department_name": pl.String,
        "list_price": pl.Float64,
        "unit_cost": pl.Float64,
        "delivery_class": pl.String,
        "made_to_order_flag": pl.Boolean,
        "department_sort": pl.Int32,
        "quantity": pl.Int32,
        "gross_sales_amount": pl.Float64,
        "discount_pct": pl.Float64,
        "discount_type": pl.String,
        "unit_selling_price": pl.Float64,
        "discount_amount": pl.Float64,
        "written_sales_amount": pl.Float64,
        "cost_amount": pl.Float64,
        "merchandise_margin_amount": pl.Float64,
        "final_sale_flag": pl.Boolean,
        "fulfillment_method": pl.String,
        "delivery_id": pl.Int64,
        "distribution_center_id": pl.Int32,
        "carrier_id": pl.Int32,
        "promised_date": pl.Date,
        "backorder_flag": pl.Boolean,
        "backorder_receipt_date": pl.Date,
        "backorder_wait_days": pl.Int32,
        "dispatch_date": pl.Date,
        "ready_for_pickup_date": pl.Date,
        "fulfilled_date": pl.Date,
        "arrived_damaged_flag": pl.Boolean,
        "payment_method": pl.String,
        "delivery_fee_amount": pl.Float64,
        "promotion_id": pl.Int32,
        "customer_market_store_id": pl.Int32,
        "sales_tax_rate": pl.Float64,
        "returned_quantity": pl.Int32,
        "refund_amount": pl.Float64,
        "net_sales_amount": pl.Float64,
        "line_status": pl.String,
        "line_status_sort": pl.Int32,
    },
    "fact_return": {
        "return_id": pl.Int32,
        "pre_window_order_flag": pl.Boolean,
        "order_line_id": pl.Int32,
        "order_id": pl.Int32,
        "customer_id": pl.Int32,
        "order_date": pl.Date,
        "channel_id": pl.Int32,
        "attributed_store_id": pl.Int32,
        "product_id": pl.Int32,
        "return_reason_id": pl.Int32,
        "return_request_date": pl.Date,
        "days_since_delivery": pl.Int32,
        "return_window_days": pl.Int32,
        "fault_party": pl.String,
        "return_quantity": pl.Int32,
        "return_merchandise_amount": pl.Float64,
        "restocking_fee_amount": pl.Float64,
        "return_method": pl.String,
        "return_store_id": pl.Int32,
        "receiving_distribution_center_id": pl.Int32,
        "received_date": pl.Date,
        "refund_date": pl.Date,
        "return_status": pl.String,
        "return_status_sort": pl.Int32,
        "refund_amount": pl.Float64,
        "disposition": pl.String,
        "recovery_amount": pl.Float64,
    },
    "fact_sales_plan_monthly": {
        "plan_id": pl.Int32,
        "store_id": pl.Int32,
        "plan_month": pl.Date,
        "region_id": pl.Int32,
        "partial_month_flag": pl.Boolean,
        "comp_store_flag": pl.Boolean,
        "trading_days": pl.Int32,
        "showroom_sales_amount": pl.Float64,
        "remote_sales_amount": pl.Float64,
        "actual_sales_amount": pl.Float64,
        "prior_year_sales_amount": pl.Float64,
        "plan_sales_amount": pl.Float64,
        "variance_amount": pl.Float64,
        "variance_pct": pl.Float64,
    },
    "fact_store_traffic_daily": {
        "store_traffic_id": pl.Int32,
        "store_id": pl.Int32,
        "date": pl.Date,
        "store_format": pl.String,
        "trading_hours": pl.Float64,
        "transactions": pl.Int32,
        "design_service_orders": pl.Int32,
        "units_sold": pl.Int32,
        "written_sales_amount": pl.Float64,
        "visitors": pl.Int32,
        "conversion_rate": pl.Float64,
        "average_order_value": pl.Float64,
    },
    "fact_web_traffic_daily": {
        "web_traffic_id": pl.Int32,
        "date": pl.Date,
        "channel_id": pl.Int32,
        "traffic_source": pl.String,
        "orders": pl.Int32,
        "new_customer_orders": pl.Int32,
        "written_sales_amount": pl.Float64,
        "sessions": pl.Int32,
        "product_view_sessions": pl.Int32,
        "add_to_cart_sessions": pl.Int32,
        "checkout_sessions": pl.Int32,
        "marketing_spend": pl.Float64,
    },
}
# END CSV COLUMN TYPES


lines = load_table("fact_order_line")
orders = load_table("fact_order")
deliveries = load_table("fact_delivery")
returns = load_table("fact_return")
traffic = load_table("fact_store_traffic_daily")
web = load_table("fact_web_traffic_daily")
inventory = load_table("fact_inventory_monthly")
plan = load_table("fact_sales_plan_monthly")
stores = load_table("dim_store")
regions = load_table("dim_region")
carriers = load_table("dim_carrier")
reasons = load_table("dim_return_reason")
customers = load_table("dim_customer")

print("Row counts")
for name, df in {
    "fact_order": orders, "fact_order_line": lines, "fact_delivery": deliveries, "fact_return": returns,
    "fact_store_traffic_daily": traffic, "fact_web_traffic_daily": web, "fact_inventory_monthly": inventory,
    "fact_sales_plan_monthly": plan, "dim_customer": customers,
}.items():
    print(f"  {name}: {df.height:,}")

print("\nMonthly sales bridge: gross to written to net (the last months are still collecting returns)")
# A date shift can leave the first and last months holding only some of their days. days_in_data counts the days
# of each month that fall inside the order dates, and partial_month marks a month that is short of its full
# length, so a trend chart can leave those months out.
first_day, last_day = lines["order_date"].min(), lines["order_date"].max()
print_table(
    lines.group_by("sales_month")
    .agg(
        pl.sum("gross_sales_amount").round(2).alias("gross_sales"),
        pl.sum("discount_amount").round(2).alias("discounts"),
        pl.sum("written_sales_amount").round(2).alias("written_sales"),
        pl.sum("refund_amount").round(2).alias("refunds"),
        pl.sum("net_sales_amount").round(2).alias("net_sales"),
    )
    .with_columns(
        ((pl.min_horizontal(pl.col("sales_month").dt.month_end(), pl.lit(last_day))
          - pl.max_horizontal(pl.col("sales_month"), pl.lit(first_day))).dt.total_days() + 1)
        .cast(pl.Int64).alias("days_in_data"),
    )
    .with_columns((pl.col("days_in_data") < pl.col("sales_month").dt.month_end().dt.day()).alias("partial_month"))
    .sort("sales_month"),
    max_rows=None,  # every month, so the newest one shows after a date shift lengthens the window
)

print("\nOrder headers against their lines")
rollup = lines.group_by("order_id").agg(pl.len().alias("lines"), pl.sum("written_sales_amount").alias("written"),
                                        pl.sum("refund_amount").alias("refunds"))
compared = orders.join(rollup, on="order_id")
gaps = compared.filter((pl.col("line_count") != pl.col("lines"))
                       | ((pl.col("written_sales_amount") - pl.col("written")).abs() > 0.02)
                       | ((pl.col("refund_amount") - pl.col("refunds")).abs() > 0.02)).height
print(f"  orders compared: {compared.height:,}, orders with a gap: {gaps:,}")

# Comparable stores only. The variance moves away from the all-store chart on the store page only in a region
# with stores that are not yet comparable, such as a newly opened one, or that closed during the year, because a
# store drops out of comp in the month it closes. The Northeast's comp growth includes the Shadyside customers
# credited to King of Prussia after Shadyside closed, which its own prior-year sales do not. When a new showroom
# opened in a market an older store served, the older store's plan leaves that market out from the opening day while
# its prior-year sales keep it, so that store's comp growth runs below its variance to plan.
latest_year = plan["plan_month"].max().year
print(f"\n{latest_year} plan versus actual by region, comparable stores with a prior year")
print_table(
    plan.filter((pl.col("plan_month").dt.year() == latest_year) & pl.col("comp_store_flag")
                & pl.col("prior_year_sales_amount").is_not_null())
    .join(regions.select("region_id", "region_name"), on="region_id")
    .group_by("region_name")
    .agg(pl.col("store_id").n_unique().alias("comp_stores"),
         pl.sum("plan_sales_amount").round(0).alias("plan"),
         pl.sum("actual_sales_amount").round(0).alias("actual"),
         pl.sum("prior_year_sales_amount").round(0).alias("prior_year"))
    .with_columns((pl.col("actual") / pl.col("plan") - 1).round(4).alias("variance_pct"),
                  (pl.col("actual") / pl.col("prior_year") - 1).round(4).alias("comp_growth_pct"))
    .sort(["variance_pct", "region_name"], descending=[True, False])
)

print("\nStore conversion by format (Showroom is the standard store format)")
print_table(
    traffic.group_by("store_format")
    .agg(pl.sum("visitors"), pl.sum("transactions"), pl.sum("written_sales_amount").round(0).alias("written_sales"))
    .with_columns((pl.col("transactions") / pl.col("visitors")).round(4).alias("conversion_rate"),
                  (pl.col("written_sales") / pl.col("transactions")).round(2).alias("average_order_value"))
    .sort("conversion_rate")
)

print("\nReturn rate by department")
sold = lines.filter(pl.col("fulfilled_date").is_not_null()).group_by("department_name").agg(
    pl.sum("written_sales_amount").alias("sold"))
returned = returns.join(lines.select("order_line_id", "department_name"), on="order_line_id").group_by(
    "department_name").agg(pl.sum("return_merchandise_amount").alias("returned"),
                           pl.sum("restocking_fee_amount").round(0).alias("restocking_fees"))
print_table(sold.join(returned, on="department_name")
            .with_columns((pl.col("returned") / pl.col("sold")).round(4).alias("return_rate"))
            .sort(["return_rate", "department_name"], descending=[True, False]))

print("\nTop return reasons")
print_table(
    returns.join(reasons.select("return_reason_id", "return_reason", "fault_party"), on=["return_reason_id", "fault_party"])
    .group_by("return_reason", "fault_party")
    .agg(pl.len().alias("returns"), pl.sum("refund_amount").round(0).alias("refunds"))
    .sort(["returns", "return_reason"], descending=[True, False])
)

# Delivered rows only. Lead time by order month is understated for the last four months of the window, because
# made-to-order deliveries from those months are still open and only the fastest have a date. To chart lead time
# over time, group by the delivered month instead, or leave out the last four order months.
print("\nDelivery promise kept by type and carrier")
print_table(
    deliveries.filter(pl.col("delivered_date").is_not_null())
    .join(carriers.select("carrier_id", "carrier_name"), on="carrier_id", how="left")
    .group_by("delivery_type", "carrier_name")
    .agg(pl.len().alias("deliveries"),
         pl.mean("days_order_to_delivery").round(1).alias("avg_days"),
         pl.col("on_time_flag").mean().round(4).alias("on_time_rate"),
         (pl.sum("damaged_line_count") / pl.sum("line_count")).round(4).alias("damaged_line_rate"))
    .sort("delivery_type", "carrier_name")
)

print("\nPaid media by traffic source")
print_table(
    web.group_by("traffic_source")
    .agg(pl.sum("sessions"), pl.sum("orders"), pl.sum("new_customer_orders"),
         pl.sum("marketing_spend").round(0).alias("media_spend"))
    .with_columns((pl.col("orders") / pl.col("sessions")).round(4).alias("conversion_rate"),
                  pl.when(pl.col("media_spend") > 0).then(pl.col("media_spend") / pl.col("new_customer_orders"))
                  .round(2).alias("cost_per_new_customer"))
    .sort(["media_spend", "traffic_source"], descending=[True, False])
)

print("\nMonth-end stock position, last month of the window")
last = inventory["snapshot_month"].max()
print_table(
    inventory.filter(pl.col("snapshot_month") == last)
    .group_by("stock_position")
    .agg(pl.len().alias("product_center_rows"), pl.sum("ending_inventory_cost").round(0).alias("inventory_at_cost"))
    .sort(["product_center_rows", "stock_position"], descending=[True, False])
)

print("\nCustomers by acquisition channel and lifecycle segment")
print_table(
    customers.group_by("acquisition_channel", "customer_lifecycle_segment")
    .agg(pl.len().alias("customers"), pl.mean("orders_in_window").round(2).alias("avg_orders"),
         pl.mean("net_sales_in_window").round(2).alias("avg_net_sales"))
    .sort("acquisition_channel", "customer_lifecycle_segment"),
    max_rows=30,
)
