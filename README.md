# Corvellan Home & Living: a free retail dataset for Power BI, SQL and Python

![Corvellan Home & Living showroom](images/cover.webp)

A complete synthetic dataset of a fictional omnichannel home furnishings retailer: **22 tables and 3.1 million rows** covering two years of trading, from January 2024 to December 2025, in Parquet and CSV. Use it to practise Power BI, Tableau and Excel, to write SQL and Python against a real dimensional model, to build a portfolio dashboard, or to test a text-to-SQL model or data chatbot on data with known answers.

It is free under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Made by [Data for BI](https://dataforbi.com), which builds datasets like this one for other industries.

## At a glance

- **Company:** Corvellan Home & Living, omnichannel home furnishings retail (fictional)
- **Footprint:** 36 stores traded at some point in the two years, with 33 open at the start of the window and 35 at the end. They are 25 standard showrooms, 5 flagships, 3 design studios and 3 outlets in five U.S. regions, alongside the website, app, contact center and trade desk.
- **Window:** January 2024 to December 2025, daily
- **Size:** 22 tables, 3,108,731 rows
- **Formats:** Parquet in this repository (94 MB zipped), and CSV as a download (111 MB zipped)
- **Licence:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Why it is worth your time

Most free practice data is random rows in a real-looking schema. It passes a glance and fails the first pivot table. This dataset is generated to behave like the business it describes, and you can check that yourself:

- **Totals reconcile.** Every order is the sum of its own lines and refunds. Store traffic, web traffic, the sales plan and inventory all roll up exactly from the order lines.
- **Time behaves.** Nothing is delivered before it is ordered. Deliveries run Monday to Saturday, showrooms close on Thanksgiving and Christmas, and orders still open at the end of the window keep empty dates instead of invented ones.
- **Segments differ when you slice them.** Sale events lift orders well above normal days, three stores open and one closes inside the window, and one delivery partner damages more pieces than the rest.

A few results to check against your own queries:

- Made-to-order white glove deliveries keep their promised date 63 to 71 percent of the time, depending on the carrier, against 84 to 93 percent for in-stock pieces, because a late supplier means a late delivery.
- Customers rate an on-time delivery 4.2 out of 5, and a delivery 11 or more days late only 1.2.
- Design studios convert 29.6 visitors in a hundred into a sale and flagships 5.7, because studios sell by appointment and flagships draw browsers.

## What the data shows

<table>
<tr>
<td><img src="images/charts/monthly-written-and-net-sales.png" alt="Monthly Written and Net Sales"></td>
<td><img src="images/charts/plan-variance-by-region.png" alt="Sales Variance to Plan by Region"></td>
</tr>
<tr>
<td><img src="images/charts/white-glove-promise-kept.png" alt="White Glove Promise Kept by Carrier"></td>
<td><img src="images/charts/survey-rating-by-lateness.png" alt="Delivery Survey Rating by Days Late"></td>
</tr>
</table>

All eight chart previews, with what each one measures, are in [docs/charts.md](docs/charts.md).

## The company

Corvellan sells its own private-label furniture, rugs, lighting, bedding and decor through a chain of stores, a website, a shopping app, a contact center and a trade desk for interior designers. Big pieces travel by white glove delivery from three distribution centers, many of them built to order, while smaller items ship by parcel or wait at a store for pickup. Each order traces back to the promotion, traffic source and associate that won it, and forward to its carrier, its returns and the store plan it counted against. Stock ties to the same products by center and month.

The full story, with its history, regions and operating rules, is in [company-profile.md](company-profile.md).

## Tables

| Table | Rows | One row is | What it holds |
|---|---:|---|---|
| [`fact_order_line`](data-dictionary.md#fact_order_line) | 1,176,361 | Product line on an order. Each product appears once per order | One row per product line on an order: its sales, discounts, margin and fulfillment, and the refunds on that line. Returns of orders placed before the window are only in fact_return. |
| [`fact_order`](data-dictionary.md#fact_order) | 426,844 | Customer order | Order header. Money rolls up from the order's own lines and refunds; status follows its lines. |
| [`fact_delivery`](data-dictionary.md#fact_delivery) | 490,113 | Fulfillment group of an order placed in the window. Carry-out lines have no delivery. Orders placed before 2024 are not in the kit, so their deliveries in early 2024 are not either (see delivered_date) | One row per delivery, parcel shipment or store pickup, rolled up from its order lines. |
| [`fact_return`](data-dictionary.md#fact_return) | 74,573 | Returned order line with a return requested in the window, including returns of orders placed before it, which carry no order line | One row per returned order line, with reason, refund, restocking fee, method and disposition. |
| [`fact_sales_plan_monthly`](data-dictionary.md#fact_sales_plan_monthly) | 833 | Store per month the store traded | Monthly sales plan against actual written sales per store market. |
| [`fact_store_traffic_daily`](data-dictionary.md#fact_store_traffic_daily) | 25,186 | Store per day the store traded. Thanksgiving and Christmas Day are closed, and so are the few days a storm closed a store | Door counts, transactions and written sales per store and trading day. |
| [`fact_web_traffic_daily`](data-dictionary.md#fact_web_traffic_daily) | 6,579 | Day, channel and traffic source | Daily website and app sessions, funnel steps, orders and spend by traffic source. |
| [`fact_inventory_monthly`](data-dictionary.md#fact_inventory_monthly) | 127,277 | Stocked product, distribution center and month, from the launch month to the month a discontinued product's last orders left the center. Made-to-order products are built for each order and hold no stock. Showroom carry-out stock, and returns taken back at a showroom, are held at the stores and are not part of this table | Month-end stock position per stocked product and distribution center. |
| [`dim_date`](data-dictionary.md#dim_date) | 1,461 | Calendar date over the window, with a whole year either side | Daily calendar with retail fiscal periods, holidays and showroom closures. |
| [`dim_customer`](data-dictionary.md#dim_customer) | 776,017 | Customer | Every retail and trade customer who has ever ordered, back to the first store's opening, whether still buying or lapsed. Most customers who joined years ago have no order in the window. |
| [`dim_product`](data-dictionary.md#dim_product) | 2,383 | SKU | The private-label assortment: furniture, rugs, lighting, decor, bedding and tabletop. |
| [`dim_category`](data-dictionary.md#dim_category) | 37 | Merchandise category | Merchandise categories rolled up to ten departments. |
| [`dim_store`](data-dictionary.md#dim_store) | 36 | Store | Showrooms, flagships, design studios and outlets, with trading dates and the month each became a comparable store (one trading for more than 13 full months). |
| [`dim_region`](data-dictionary.md#dim_region) | 5 | Region | Five operating regions and the distribution center that serves each. |
| [`dim_channel`](data-dictionary.md#dim_channel) | 5 | Sales channel | Sales channels an order can be written in. |
| [`dim_promotion`](data-dictionary.md#dim_promotion) | 42 | Promotional event | The promotional calendar of the two years: sitewide and category sales, app flash sales, Circle member days and a free delivery week each year. Events never overlap. The last row is the next January's Winter Semi-Annual Sale, which opens just after the window: it was already on the calendar when the window closed, so it has no orders, but shoppers hold back for it in late December. |
| [`dim_associate`](data-dictionary.md#dim_associate) | 912 | Associate employment | Store, contact center and trade desk staff, with hire and exit dates. selling_role_flag marks the roles that write orders; store managers, assistant managers and contact center supervisors write none. |
| [`dim_carrier`](data-dictionary.md#dim_carrier) | 5 | Carrier | In-house fleet, white glove partners and parcel carriers. |
| [`dim_distribution_center`](data-dictionary.md#dim_distribution_center) | 3 | Distribution center | Distribution centers that hold stocked furniture and home goods and ship home deliveries. Floor areas are the buildings today: the Central Distribution Center opened at 240,000 square feet in 2009 and was expanded in 2014 and 2019. |
| [`dim_return_reason`](data-dictionary.md#dim_return_reason) | 12 | Return reason | Why customers send merchandise back, and who is at fault. |
| [`dim_supplier`](data-dictionary.md#dim_supplier) | 38 | Supplier | Makers that supply Corvellan's private-label assortment. |
| [`dim_traffic_source`](data-dictionary.md#dim_traffic_source) | 9 | Traffic source | Marketing sources that website and app sessions and orders are attributed to. |

Every column, with its type, meaning and example values, is in [data-dictionary.md](data-dictionary.md).

## How the tables join

`fact_order_line` sits at the centre: every sale, delivery and return traces back to a line. The diagram shows the tables around it, and the table after it lists every join. Each key joins to the primary key of the dimension it names (`pickup_store_id` to `dim_store.store_id`, for example), and every date joins to `dim_date.date`.

Strictly, this is a snowflake schema, because product joins on to category and supplier, and store joins on to region. The active joins form a star around each fact, which is what Power BI wants.

![How fact_order_line joins the rest of the model](images/star-schema.png)

| Table | Joins to |
|---|---|
| `fact_order_line` | `order_id` to `fact_order` *(inactive)*, `order_date` to `dim_date`, `customer_id` to `dim_customer`, `channel_id` to `dim_channel`, `store_id` to `dim_store` *(inactive)*, `attributed_store_id` to `dim_store`, `customer_market_store_id` to `dim_store` *(inactive)*, `product_id` to `dim_product`, `associate_id` to `dim_associate`, `distribution_center_id` to `dim_distribution_center`, `carrier_id` to `dim_carrier`, `promotion_id` to `dim_promotion`, `traffic_source` to `dim_traffic_source`, `promised_date` to `dim_date` *(inactive)*, `dispatch_date` to `dim_date` *(inactive)*, `fulfilled_date` to `dim_date` *(inactive)*, `ready_for_pickup_date` to `dim_date` *(inactive)*, `backorder_receipt_date` to `dim_date` *(inactive)* |
| `fact_order` | `order_date` to `dim_date`, `customer_id` to `dim_customer`, `channel_id` to `dim_channel`, `store_id` to `dim_store` *(inactive)*, `attributed_store_id` to `dim_store`, `associate_id` to `dim_associate`, `promotion_id` to `dim_promotion`, `traffic_source` to `dim_traffic_source` |
| `fact_delivery` | `order_id` to `fact_order` *(inactive)*, `customer_id` to `dim_customer`, `order_date` to `dim_date`, `channel_id` to `dim_channel`, `attributed_store_id` to `dim_store`, `pickup_store_id` to `dim_store` *(inactive)*, `distribution_center_id` to `dim_distribution_center`, `carrier_id` to `dim_carrier`, `promised_date` to `dim_date` *(inactive)*, `dispatch_date` to `dim_date` *(inactive)*, `delivered_date` to `dim_date` *(inactive)*, `ready_for_pickup_date` to `dim_date` *(inactive)* |
| `fact_return` | `order_line_id` to `fact_order_line` *(inactive)*, `order_id` to `fact_order` *(inactive)*, `customer_id` to `dim_customer`, `return_request_date` to `dim_date`, `channel_id` to `dim_channel`, `attributed_store_id` to `dim_store`, `return_store_id` to `dim_store` *(inactive)*, `receiving_distribution_center_id` to `dim_distribution_center`, `product_id` to `dim_product`, `return_reason_id` to `dim_return_reason`, `order_date` to `dim_date` *(inactive)*, `received_date` to `dim_date` *(inactive)*, `refund_date` to `dim_date` *(inactive)* |
| `fact_sales_plan_monthly` | `store_id` to `dim_store`, `region_id` to `dim_region` *(inactive)*, `plan_month` to `dim_date` |
| `fact_store_traffic_daily` | `store_id` to `dim_store`, `date` to `dim_date` |
| `fact_web_traffic_daily` | `date` to `dim_date`, `channel_id` to `dim_channel`, `traffic_source` to `dim_traffic_source` |
| `fact_inventory_monthly` | `product_id` to `dim_product`, `distribution_center_id` to `dim_distribution_center`, `snapshot_month` to `dim_date` |
| `dim_customer` | `home_store_id` to `dim_store` *(inactive)*, `acquisition_channel_id` to `dim_channel` *(inactive)*, `home_region_id` to `dim_region` *(inactive)* |
| `dim_product` | `category_id` to `dim_category`, `supplier_id` to `dim_supplier` |
| `dim_store` | `region_id` to `dim_region`, `distribution_center_id` to `dim_distribution_center` *(inactive)* |
| `dim_region` | `distribution_center_id` to `dim_distribution_center` *(inactive)* |
| `dim_associate` | `store_id` to `dim_store` *(inactive)* |

Joins marked *inactive* give a second path between the same tables, such as `attributed_store_id` beside `store_id`. Create them in Power BI as inactive relationships and use them in a measure through `USERELATIONSHIP`. [relationships.md](relationships.md) gives the cardinality of every join and the reason each inactive one exists.

## Get started

### Download

- **Parquet:** clone this repository, or download it as a ZIP from the green Code button. The tables are the `.parquet` files at the top of the repository.
- **CSV:** [download the CSV archive](https://dataforbi.com/api/library/corvellan-home/download/corvellan-home-csv.zip) (111 MB) from the [kit's page](https://dataforbi.com/store/corvellan-home), or use the [Kaggle copy](https://www.kaggle.com/datasets/dataforbicom/retail-sales-data-model-for-power-bi-and-sql).
- **Both, in one ZIP each, with no account:** the [kit's page](https://dataforbi.com/store/corvellan-home) ([Parquet ZIP](https://dataforbi.com/api/library/corvellan-home/download/corvellan-home-parquet.zip)).

### Power BI

1. Get Data, then Parquet (or Text/CSV for the CSV files), and load every table.
2. In Model view, check the relationships against the join table above. Power BI guesses some joins by column name; keep the ones in the table, delete any others, and set the ones marked inactive to inactive.
3. Mark `dim_date` as the date table on its `date` column.
4. Stock columns such as `ending_on_hand_units` are balances. Summing them over months counts the same stock again and again, so measure them at month end (`LASTDATE`, or `CLOSINGBALANCEMONTH`). The data dictionary lists every balance column.
5. Read the starter queries in [`scripts/getting-started.sql`](scripts/getting-started.sql). They show how each table adds up, which is a good guide for your first measures.

### SQL with DuckDB

From the repository root:

```bash
duckdb -c ".read scripts/getting-started.sql"
```

The script creates a view per table and runs a set of starter queries. Or query a file directly:

```sql
SELECT d.year, d.month_num, SUM(l.net_sales_amount) AS net_sales
FROM 'fact_order_line.parquet' AS l
JOIN 'dim_date.parquet' AS d ON d.date = l.order_date
GROUP BY ALL ORDER BY ALL;
```

### Python

```bash
pip install polars pandas pyarrow
python scripts/getting-started.py
```

```python
import pandas as pd

lines = pd.read_parquet("fact_order_line.parquet")
lines.groupby("sales_month")["net_sales_amount"].sum()
```

### Tableau and Excel

Use the CSV files. In Tableau, relate the tables on the keys in the join table. In Excel, load `fact_order_line` through Power Query into the data model, because it has more rows than a worksheet holds.

## Questions to answer

- **Sales bridge:** Walk from gross sales through discounts and refunds to net sales by month, channel, department and promotion.
- **Plan versus actual:** Rank stores and regions on plan attainment and comparable growth, with the openings and the closure in view.
- **Traffic and conversion:** Compare web sources on conversion and cost per new customer, and store formats on conversion and order value.
- **Delivery and returns:** Follow promise kept by carrier and supplier, survey ratings as deliveries run late, and damage into returns.
- **Seasonality and stock:** Compare outdoor sales in cold and warm regions, and track stockouts, backorders and overstock by product and center.
- **Customer value:** Compare acquisition channels and cohorts on repeat rate, lifecycle segment, Circle tier and net sales.

## Move the dates

The data runs from January 2024 to December 2025. To make it end on another date, run the date-shift script from the repository root. It rewrites the files in place, moves every date and date key and rebuilds the calendar, so joins and durations still hold:

```bash
python scripts/shift-dates.py --end-date 2027-12-31
```

The options and a DuckDB version are in [scripts/README-date-shift.md](scripts/README-date-shift.md).

## Good to know

- The company, its stores, products, suppliers, carriers, customers and staff are invented. Store cities are real US cities. Any resemblance to a real business is a coincidence.
- Orders, deliveries and returns still open at the end of 2025 have empty completion dates, and statuses are as of 31 December 2025.
- Inventory covers the distribution centers only. Made-to-order pieces and showroom floor stock are outside it, so stock turns about seven times a year.
- A date shift that keeps weekdays (364 or 728 days) moves Christmas off the 25th, so a few rows then fall on the new closed day. A month shift keeps the dates themselves.

## Licence and credit

The data, scripts and documents are released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). You may share and adapt them for any purpose, including commercial use, as long as you give credit. Please credit it as:

> Corvellan Home & Living dataset by Data for BI (https://dataforbi.com), licensed under CC BY 4.0.

A citation file is included, so GitHub's "Cite this repository" button gives the same line.

## More from Data for BI

[Data for BI](https://dataforbi.com) makes datasets like this one for other industries, each one a fictional company with its own story, tables and chart previews. Questions or problems with this dataset: open an issue here or write to support@dataforbi.com.
