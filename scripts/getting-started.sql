-- Corvellan Home & Living starter SQL
-- This copy reads the Parquet files of this download. Run it with DuckDB from the folder that holds them:
--   duckdb -c ".read scripts/getting-started.sql"

CREATE OR REPLACE VIEW dim_date AS SELECT * FROM read_parquet('dim_date.parquet');
CREATE OR REPLACE VIEW dim_region AS SELECT * FROM read_parquet('dim_region.parquet');
CREATE OR REPLACE VIEW dim_distribution_center AS SELECT * FROM read_parquet('dim_distribution_center.parquet');
CREATE OR REPLACE VIEW dim_store AS SELECT * FROM read_parquet('dim_store.parquet');
CREATE OR REPLACE VIEW dim_channel AS SELECT * FROM read_parquet('dim_channel.parquet');
CREATE OR REPLACE VIEW dim_carrier AS SELECT * FROM read_parquet('dim_carrier.parquet');
CREATE OR REPLACE VIEW dim_return_reason AS SELECT * FROM read_parquet('dim_return_reason.parquet');
CREATE OR REPLACE VIEW dim_supplier AS SELECT * FROM read_parquet('dim_supplier.parquet');
CREATE OR REPLACE VIEW dim_category AS SELECT * FROM read_parquet('dim_category.parquet');
CREATE OR REPLACE VIEW dim_product AS SELECT * FROM read_parquet('dim_product.parquet');
CREATE OR REPLACE VIEW dim_promotion AS SELECT * FROM read_parquet('dim_promotion.parquet');
CREATE OR REPLACE VIEW dim_associate AS SELECT * FROM read_parquet('dim_associate.parquet');
CREATE OR REPLACE VIEW dim_customer AS SELECT * FROM read_parquet('dim_customer.parquet');
CREATE OR REPLACE VIEW dim_traffic_source AS SELECT * FROM read_parquet('dim_traffic_source.parquet');
CREATE OR REPLACE VIEW fact_order AS SELECT * FROM read_parquet('fact_order.parquet');
CREATE OR REPLACE VIEW fact_order_line AS SELECT * FROM read_parquet('fact_order_line.parquet');
CREATE OR REPLACE VIEW fact_delivery AS SELECT * FROM read_parquet('fact_delivery.parquet');
CREATE OR REPLACE VIEW fact_return AS SELECT * FROM read_parquet('fact_return.parquet');
CREATE OR REPLACE VIEW fact_store_traffic_daily AS SELECT * FROM read_parquet('fact_store_traffic_daily.parquet');
CREATE OR REPLACE VIEW fact_web_traffic_daily AS SELECT * FROM read_parquet('fact_web_traffic_daily.parquet');
CREATE OR REPLACE VIEW fact_inventory_monthly AS SELECT * FROM read_parquet('fact_inventory_monthly.parquet');
CREATE OR REPLACE VIEW fact_sales_plan_monthly AS SELECT * FROM read_parquet('fact_sales_plan_monthly.parquet');

-- 0. Row counts and date ranges of the facts.
SELECT 'fact_order' AS table_name, COUNT(*) AS rows, MIN(order_date) AS first_date, MAX(order_date) AS last_date FROM fact_order
UNION ALL SELECT 'fact_order_line', COUNT(*), MIN(order_date), MAX(order_date) FROM fact_order_line
UNION ALL SELECT 'fact_delivery', COUNT(*), MIN(order_date), MAX(delivered_date) FROM fact_delivery
UNION ALL SELECT 'fact_return', COUNT(*), MIN(return_request_date), MAX(return_request_date) FROM fact_return
UNION ALL SELECT 'fact_store_traffic_daily', COUNT(*), MIN(date), MAX(date) FROM fact_store_traffic_daily
UNION ALL SELECT 'fact_web_traffic_daily', COUNT(*), MIN(date), MAX(date) FROM fact_web_traffic_daily
UNION ALL SELECT 'fact_inventory_monthly', COUNT(*), MIN(snapshot_month), MAX(snapshot_month) FROM fact_inventory_monthly
UNION ALL SELECT 'fact_sales_plan_monthly', COUNT(*), MIN(plan_month), MAX(plan_month) FROM fact_sales_plan_monthly;

-- 1. Monthly sales bridge: gross to written to net. Written sales are after discounts and before returns.
--    Refunds count against the month of the original order, so the latest months are still collecting
--    returns and their net sales will come down. A date shift can leave the first and last months holding
--    only some of their days: days_in_data counts the days of each month inside the order dates, and
--    partial_month marks a month short of its full length, so a trend chart can leave it out.
WITH span AS (
  SELECT MIN(order_date) AS first_day, MAX(order_date) AS last_day FROM fact_order_line
), bridge AS (
  SELECT
    sales_month,
    ROUND(SUM(gross_sales_amount), 2) AS gross_sales,
    ROUND(SUM(discount_amount), 2) AS discounts,
    ROUND(SUM(written_sales_amount), 2) AS written_sales,
    ROUND(SUM(refund_amount), 2) AS refunds,
    ROUND(SUM(net_sales_amount), 2) AS net_sales,
    ROUND(SUM(merchandise_margin_amount) / SUM(written_sales_amount), 4) AS merchandise_margin_pct
  FROM fact_order_line
  GROUP BY 1
)
SELECT
  b.*,
  DATE_DIFF('day', GREATEST(b.sales_month, s.first_day), LEAST(LAST_DAY(b.sales_month), s.last_day)) + 1
    AS days_in_data,
  DATE_DIFF('day', GREATEST(b.sales_month, s.first_day), LEAST(LAST_DAY(b.sales_month), s.last_day)) + 1
    < DAY(LAST_DAY(b.sales_month)) AS partial_month
FROM bridge b
CROSS JOIN span s
ORDER BY 1;

-- 2. Order headers reconcile to their lines. Every count is zero.
WITH l AS (
  SELECT order_id, COUNT(*) AS lines, SUM(written_sales_amount) AS written, SUM(delivery_fee_amount) AS fees,
         SUM(refund_amount) AS refunds
  FROM fact_order_line
  GROUP BY 1
)
SELECT
  SUM(CASE WHEN o.line_count <> l.lines THEN 1 ELSE 0 END) AS line_count_gaps,
  SUM(CASE WHEN ABS(o.written_sales_amount - l.written) > 0.02 THEN 1 ELSE 0 END) AS written_sales_gaps,
  SUM(CASE WHEN ABS(o.delivery_fee_amount - l.fees) > 0.02 THEN 1 ELSE 0 END) AS fee_gaps,
  SUM(CASE WHEN ABS(o.refund_amount - l.refunds) > 0.02 THEN 1 ELSE 0 END) AS refund_gaps
FROM fact_order o
JOIN l USING (order_id);

-- 3. Plan versus actual by region in the latest year, comparable stores only. Comparable stores are those past
--    their first 13 full months of trading (dim_store.comp_start_date), and comp_growth_pct compares them with
--    the same months a year before. The variance moves away from the all-store chart on the store page only in a
--    region with stores that are not yet comparable, such as a newly opened one, or that closed during the year,
--    because a store drops out of comp in the month it closes. The Northeast's comp growth
--    includes the Shadyside customers credited to King of Prussia after Shadyside closed, which King of
--    Prussia's own sales of a year earlier do not. When a new showroom opened in a market an older store served,
--    the older store's plan leaves that market out from the opening day while its sales of a year earlier keep
--    it, so that store's comp growth runs below its variance to plan.
SELECT
  r.region_name,
  COUNT(DISTINCT p.store_id) AS comp_stores,
  ROUND(SUM(p.plan_sales_amount), 0) AS plan_sales,
  ROUND(SUM(p.actual_sales_amount), 0) AS actual_sales,
  ROUND(SUM(p.actual_sales_amount) / SUM(p.plan_sales_amount) - 1, 4) AS variance_pct,
  ROUND(SUM(p.actual_sales_amount) / SUM(p.prior_year_sales_amount) - 1, 4) AS comp_growth_pct
FROM fact_sales_plan_monthly p
JOIN dim_region r USING (region_id)
WHERE YEAR(p.plan_month) = (SELECT MAX(YEAR(plan_month)) FROM fact_sales_plan_monthly)
  AND p.comp_store_flag AND p.prior_year_sales_amount IS NOT NULL
GROUP BY 1
ORDER BY variance_pct DESC, r.region_name;

-- 4. Store conversion by format and weekday. 'Showroom' in store_format is the standard store; the
--    Showroom channel covers orders written in a store of any format.
SELECT
  t.store_format,
  d.day_name,
  SUM(t.visitors) AS visitors,
  SUM(t.transactions) AS transactions,
  ROUND(SUM(t.transactions) / SUM(t.visitors), 4) AS conversion_rate,
  ROUND(SUM(t.written_sales_amount) / NULLIF(SUM(t.transactions), 0), 2) AS average_order_value
FROM fact_store_traffic_daily t
JOIN dim_date d ON d.date = t.date
GROUP BY 1, 2, d.day_of_week
ORDER BY 1, d.day_of_week;

-- 5. Return rate and return cost by category, with the most common reason. Two reasons can tie on
--    count, so the tie goes to the reason that sorts first by name, and every run gives the same answer.
WITH sold AS (
  SELECT category_name, SUM(written_sales_amount) AS sold
  FROM fact_order_line
  WHERE fulfilled_date IS NOT NULL
  GROUP BY 1
), returned AS (
  SELECT l.category_name,
         SUM(r.return_merchandise_amount) AS returned,
         SUM(r.restocking_fee_amount) AS restocking_fees,
         SUM(r.recovery_amount) AS recovered
  FROM fact_return r
  JOIN fact_order_line l USING (order_line_id)
  GROUP BY 1
), reasons AS (
  SELECT l.category_name, rr.return_reason, COUNT(*) AS returns
  FROM fact_return r
  JOIN fact_order_line l USING (order_line_id)
  JOIN dim_return_reason rr USING (return_reason_id)
  GROUP BY 1, 2
), top_reason AS (
  SELECT category_name, return_reason AS top_reason
  FROM reasons
  QUALIFY ROW_NUMBER() OVER (PARTITION BY category_name ORDER BY returns DESC, return_reason) = 1
)
SELECT s.category_name,
       ROUND(r.returned / s.sold, 4) AS return_rate,
       ROUND(r.restocking_fees, 0) AS restocking_fees,
       ROUND(r.recovered, 0) AS recovered_cost,
       t.top_reason
FROM sold s
JOIN returned r USING (category_name)
JOIN top_reason t USING (category_name)
ORDER BY return_rate DESC, s.category_name;

-- 6. Delivery promise kept by delivery type and carrier, over the deliveries that have arrived. Lead time by
--    order month is understated for the last four months of the window, because made-to-order deliveries from
--    those months are still open and only the fastest have a date. To chart lead time over time, group by the
--    delivered month instead, or leave out the last four order months.
SELECT
  d.delivery_type,
  c.carrier_name,
  COUNT(*) AS deliveries,
  ROUND(AVG(d.days_order_to_delivery), 1) AS avg_days_order_to_delivery,
  ROUND(AVG(CASE WHEN d.on_time_flag THEN 1 ELSE 0 END), 4) AS on_time_rate,
  ROUND(SUM(d.damaged_line_count) / SUM(d.line_count), 4) AS damaged_line_rate
FROM fact_delivery d
LEFT JOIN dim_carrier c USING (carrier_id)
WHERE d.delivered_date IS NOT NULL
GROUP BY 1, 2
ORDER BY 1, 2;

-- 7. Paid media efficiency by traffic source, with the paid or organic grouping from dim_traffic_source.
SELECT
  w.traffic_source,
  s.paid_or_organic,
  SUM(w.sessions) AS sessions,
  SUM(w.orders) AS orders,
  ROUND(SUM(w.orders) / SUM(w.sessions), 4) AS conversion_rate,
  ROUND(SUM(w.marketing_spend), 0) AS media_spend,
  ROUND(NULLIF(SUM(w.marketing_spend), 0) / NULLIF(SUM(w.new_customer_orders), 0), 2) AS cost_per_new_customer,
  ROUND(SUM(w.written_sales_amount) / NULLIF(SUM(w.marketing_spend), 0), 2) AS sales_per_media_dollar
FROM fact_web_traffic_daily w
JOIN dim_traffic_source s USING (traffic_source)
GROUP BY 1, 2
ORDER BY media_spend DESC, w.traffic_source;

-- 8. Month-end stock position by distribution center over the newest 12 months. Delete the WHERE line to
--    see every month (the DuckDB command line then shows only the first and last rows).
SELECT
  dc.distribution_center_name,
  i.snapshot_month,
  ROUND(SUM(i.ending_inventory_cost), 0) AS inventory_at_cost,
  ROUND(AVG(CASE WHEN i.stock_position = 'Out of Stock' THEN 1 ELSE 0 END), 4) AS out_of_stock_share,
  ROUND(AVG(CASE WHEN i.stock_position = 'Overstock' THEN 1 ELSE 0 END), 4) AS overstock_share
FROM fact_inventory_monthly i
JOIN dim_distribution_center dc USING (distribution_center_id)
WHERE i.snapshot_month > (SELECT MAX(snapshot_month) FROM fact_inventory_monthly) - INTERVAL 12 MONTH
GROUP BY 1, 2
ORDER BY 1, 2;

-- 9. Customer value by acquisition channel and lifecycle segment.
SELECT
  acquisition_channel,
  customer_lifecycle_segment,
  COUNT(*) AS customers,
  ROUND(AVG(orders_in_window), 2) AS avg_orders,
  ROUND(AVG(net_sales_in_window), 2) AS avg_net_sales
FROM dim_customer
GROUP BY 1, 2
ORDER BY 1, 2;
