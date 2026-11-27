# Corvellan Home & Living: how the tables join

Each row below is one relationship: the column on the left holds the key of the table on the right. In Power BI, create each one in Model view from the left column to the right column, as many to one with a single filter direction, unless the Cardinality column says otherwise.

Before you load the tables into Power BI, turn off File, Options and settings, Options, Current file, Data Load, "Autodetect new relationships after data is loaded". Power BI otherwise creates relationships by itself wherever a column name appears in two tables and is unique in one of them, and those guesses can use the wrong key. In this kit it would, for example, make `fact_order.store_id` to `dim_store.store_id` an active relationship, although this guide keeps it inactive and uses another key for that table. If the tables are loaded already, open Manage relationships and delete every relationship that is not in the table below before you create the ones listed.

Turn off Auto date/time too, in the same place: Options, Current file, Data Load, untick "Auto date/time" under Time intelligence. Power BI otherwise builds a hidden date table for every date column in the kit, which makes the model larger and fills the field list with automatic Year, Quarter and Month levels. After you load the tables, mark `dim_date` on its `date` column as the date table: select the table, then Table tools, Mark as date table, and pick that column. Every relationship to the calendar joins on that column, and time intelligence functions such as TOTALYTD and SAMEPERIODLASTYEAR need the marked date table.

Power BI keeps only one active path between two tables. Make the relationships marked Active active. Create the others as inactive relationships and switch to them in a measure with USERELATIONSHIP when the note says so.

| From table | Column | To table | Column | Cardinality | Active | Note |
|---|---|---|---|---|---|---|
| `fact_order` | `order_date` | `dim_date` | `date` | many to one | Yes |  |
| `fact_order` | `customer_id` | `dim_customer` | `customer_id` | many to one | Yes |  |
| `fact_order` | `channel_id` | `dim_channel` | `channel_id` | many to one | Yes |  |
| `fact_order` | `store_id` | `dim_store` | `store_id` | many to one | No | Selling store of showroom orders. It equals attributed_store_id on every showroom order and is null on the rest, so switching it on gives the showroom-only view of the active store key. |
| `fact_order` | `attributed_store_id` | `dim_store` | `store_id` | many to one | Yes |  |
| `fact_order` | `associate_id` | `dim_associate` | `associate_id` | many to one | Yes |  |
| `fact_order` | `promotion_id` | `dim_promotion` | `promotion_id` | many to one | Yes |  |
| `fact_order` | `traffic_source` | `dim_traffic_source` | `traffic_source` | many to one | Yes |  |
| `fact_order_line` | `order_id` | `fact_order` | `order_id` | many to one | No | Fact to fact, for order header columns. The line carries its own date, customer, channel, store, associate, promotion and traffic_source keys. |
| `fact_order_line` | `order_date` | `dim_date` | `date` | many to one | Yes |  |
| `fact_order_line` | `customer_id` | `dim_customer` | `customer_id` | many to one | Yes |  |
| `fact_order_line` | `channel_id` | `dim_channel` | `channel_id` | many to one | Yes |  |
| `fact_order_line` | `store_id` | `dim_store` | `store_id` | many to one | No | Selling store of showroom orders. It equals attributed_store_id on every showroom order and is null on the rest, so switching it on gives the showroom-only view of the active store key. |
| `fact_order_line` | `attributed_store_id` | `dim_store` | `store_id` | many to one | Yes |  |
| `fact_order_line` | `customer_market_store_id` | `dim_store` | `store_id` | many to one | No | Facts reach stores through attributed_store_id; use this key for sales by the customer's own market, for example to follow Shadyside's market after it closed. |
| `fact_order_line` | `product_id` | `dim_product` | `product_id` | many to one | Yes |  |
| `fact_order_line` | `associate_id` | `dim_associate` | `associate_id` | many to one | Yes |  |
| `fact_order_line` | `distribution_center_id` | `dim_distribution_center` | `distribution_center_id` | many to one | Yes |  |
| `fact_order_line` | `carrier_id` | `dim_carrier` | `carrier_id` | many to one | Yes |  |
| `fact_order_line` | `promotion_id` | `dim_promotion` | `promotion_id` | many to one | Yes |  |
| `fact_order_line` | `traffic_source` | `dim_traffic_source` | `traffic_source` | many to one | Yes |  |
| `fact_order_line` | `promised_date` | `dim_date` | `date` | many to one | No | Role-playing date: the promised date. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_order_line[promised_date], dim_date[date]). |
| `fact_order_line` | `dispatch_date` | `dim_date` | `date` | many to one | No | Role-playing date: the dispatch date. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_order_line[dispatch_date], dim_date[date]). |
| `fact_order_line` | `fulfilled_date` | `dim_date` | `date` | many to one | No | Role-playing date: the date the customer received the line. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_order_line[fulfilled_date], dim_date[date]). |
| `fact_order_line` | `ready_for_pickup_date` | `dim_date` | `date` | many to one | No | Role-playing date: the date a pickup was ready. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_order_line[ready_for_pickup_date], dim_date[date]). |
| `fact_order_line` | `backorder_receipt_date` | `dim_date` | `date` | many to one | No | Role-playing date: the backorder receipt date. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_order_line[backorder_receipt_date], dim_date[date]). |
| `fact_delivery` | `order_id` | `fact_order` | `order_id` | many to one | No | Fact to fact. The delivery carries its own date, customer, channel and store keys. |
| `fact_delivery` | `customer_id` | `dim_customer` | `customer_id` | many to one | Yes |  |
| `fact_delivery` | `order_date` | `dim_date` | `date` | many to one | Yes |  |
| `fact_delivery` | `channel_id` | `dim_channel` | `channel_id` | many to one | Yes |  |
| `fact_delivery` | `attributed_store_id` | `dim_store` | `store_id` | many to one | Yes |  |
| `fact_delivery` | `pickup_store_id` | `dim_store` | `store_id` | many to one | No | Store where a pickup is collected. It equals attributed_store_id on every pickup and is null on home deliveries, so switching it on gives the pickup-only view of the active store key. |
| `fact_delivery` | `distribution_center_id` | `dim_distribution_center` | `distribution_center_id` | many to one | Yes |  |
| `fact_delivery` | `carrier_id` | `dim_carrier` | `carrier_id` | many to one | Yes |  |
| `fact_delivery` | `promised_date` | `dim_date` | `date` | many to one | No | Role-playing date: the promised date. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_delivery[promised_date], dim_date[date]). |
| `fact_delivery` | `dispatch_date` | `dim_date` | `date` | many to one | No | Role-playing date: the dispatch date. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_delivery[dispatch_date], dim_date[date]). |
| `fact_delivery` | `delivered_date` | `dim_date` | `date` | many to one | No | Role-playing date: the delivery or collection date. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_delivery[delivered_date], dim_date[date]). |
| `fact_delivery` | `ready_for_pickup_date` | `dim_date` | `date` | many to one | No | Role-playing date: the day a pickup was ready. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_delivery[ready_for_pickup_date], dim_date[date]). |
| `fact_return` | `order_line_id` | `fact_order_line` | `order_line_id` | many to one | No | Fact to fact, for drill-through to the order line. Null for returns of orders placed before the window. Report by return date on fact_return's own keys. Each `order_line_id` appears once in this table, so Power BI may propose One to one with Both directions. Keep it Many to one with a Single direction. |
| `fact_return` | `order_id` | `fact_order` | `order_id` | many to one | No | Fact to fact, for drill-through to the order. Null for returns of orders placed before the window. |
| `fact_return` | `customer_id` | `dim_customer` | `customer_id` | many to one | Yes |  |
| `fact_return` | `return_request_date` | `dim_date` | `date` | many to one | Yes |  |
| `fact_return` | `channel_id` | `dim_channel` | `channel_id` | many to one | Yes |  |
| `fact_return` | `attributed_store_id` | `dim_store` | `store_id` | many to one | Yes |  |
| `fact_return` | `return_store_id` | `dim_store` | `store_id` | many to one | No | Store that took a return back, null on mail and carrier returns. It equals attributed_store_id on every walk-in return. After Shadyside closed, its customers mail their items back or have them collected instead. |
| `fact_return` | `receiving_distribution_center_id` | `dim_distribution_center` | `distribution_center_id` | many to one | Yes |  |
| `fact_return` | `product_id` | `dim_product` | `product_id` | many to one | Yes |  |
| `fact_return` | `return_reason_id` | `dim_return_reason` | `return_reason_id` | many to one | Yes |  |
| `fact_return` | `order_date` | `dim_date` | `date` | many to one | No | Role-playing date: the original order date. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_return[order_date], dim_date[date]). |
| `fact_return` | `received_date` | `dim_date` | `date` | many to one | No | Role-playing date: the day the return was received. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_return[received_date], dim_date[date]). |
| `fact_return` | `refund_date` | `dim_date` | `date` | many to one | No | Role-playing date: the refund date. Keep it inactive. Switch it on in a measure with USERELATIONSHIP(fact_return[refund_date], dim_date[date]). |
| `fact_store_traffic_daily` | `store_id` | `dim_store` | `store_id` | many to one | Yes |  |
| `fact_store_traffic_daily` | `date` | `dim_date` | `date` | many to one | Yes |  |
| `fact_web_traffic_daily` | `date` | `dim_date` | `date` | many to one | Yes |  |
| `fact_web_traffic_daily` | `channel_id` | `dim_channel` | `channel_id` | many to one | Yes |  |
| `fact_web_traffic_daily` | `traffic_source` | `dim_traffic_source` | `traffic_source` | many to one | Yes |  |
| `fact_inventory_monthly` | `product_id` | `dim_product` | `product_id` | many to one | Yes |  |
| `fact_inventory_monthly` | `distribution_center_id` | `dim_distribution_center` | `distribution_center_id` | many to one | Yes |  |
| `fact_inventory_monthly` | `snapshot_month` | `dim_date` | `date` | many to one | Yes |  |
| `fact_sales_plan_monthly` | `store_id` | `dim_store` | `store_id` | many to one | Yes |  |
| `fact_sales_plan_monthly` | `region_id` | `dim_region` | `region_id` | many to one | No | The plan reaches regions through dim_store. |
| `fact_sales_plan_monthly` | `plan_month` | `dim_date` | `date` | many to one | Yes |  |
| `dim_region` | `distribution_center_id` | `dim_distribution_center` | `distribution_center_id` | many to one | No | Facts reach distribution centers directly; dim_region also names the center. |
| `dim_store` | `region_id` | `dim_region` | `region_id` | many to one | Yes |  |
| `dim_store` | `distribution_center_id` | `dim_distribution_center` | `distribution_center_id` | many to one | No | Facts reach distribution centers directly; use for store-to-center views. |
| `dim_product` | `category_id` | `dim_category` | `category_id` | many to one | Yes |  |
| `dim_product` | `supplier_id` | `dim_supplier` | `supplier_id` | many to one | Yes |  |
| `dim_associate` | `store_id` | `dim_store` | `store_id` | many to one | No | Orders reach stores through fact_order.attributed_store_id; use this for staffing views. |
| `dim_customer` | `home_store_id` | `dim_store` | `store_id` | many to one | No | Facts reach stores directly. Switch it on with USERELATIONSHIP to count customers or sum sales by home store. USERELATIONSHIP raises this path's weight, so it beats the fact's own store key; path length does not decide which path wins. |
| `dim_customer` | `acquisition_channel_id` | `dim_channel` | `channel_id` | many to one | No | Facts reach channels directly; use for acquisition-channel analysis only. |
| `dim_customer` | `home_region_id` | `dim_region` | `region_id` | many to one | No | For home-region views use dim_customer.home_region_name, which filters every fact with a customer key (orders, lines, deliveries, returns) with no DAX. Switch this on only for dim_region's own columns; it then beats the facts' store keys. |

Every relationship to `dim_date` joins on `date`, not on its primary key `date_key`. Both are unique in `dim_date`; build the relationships on `date`, as listed above.

`fact_order_line.order_id` to `fact_order` is inactive, so `fact_order` does not filter `fact_order_line`. `fact_order` holds columns that `fact_order_line` does not carry, such as `order_status`. A measure on `fact_order_line` split by one of them shows its grand total on every row. Switch the relationship on inside the measure: `CALCULATE([Your measure], USERELATIONSHIP(fact_order_line[order_id], fact_order[order_id]))`. While it is on, Power BI gives the path through it priority over the fact's own keys (a path with USERELATIONSHIP outweighs an active one), so every table both facts reach filters `fact_order_line` through the keys of `fact_order` instead of its own. That moves `dim_promotion` onto `fact_order.promotion_id` instead of `fact_order_line.promotion_id` (the same on every linked row where both are set; 48,848 linked rows with no `fact_order_line.promotion_id` count under the `fact_order` value instead of under (Blank)). The keys to `dim_date`, `dim_customer`, `dim_channel`, `dim_store`, `dim_associate` and `dim_traffic_source` match on every linked row. To keep `fact_order_line` on its own keys, filter it with TREATAS instead: `CALCULATE([Your measure], TREATAS(CALCULATETABLE(VALUES(fact_order[order_id]), ALLEXCEPT(fact_order, fact_order[Column])), fact_order_line[order_id]))`, with the `fact_order` column you split by in place of Column.

`fact_delivery.order_id` to `fact_order` is inactive, so `fact_order` does not filter `fact_delivery`. `fact_order` holds columns that `fact_delivery` does not carry, such as `first_order_flag`, `basket_type`, `payment_method` and `design_service_flag`. It also reaches tables that `fact_delivery` has no key to (`dim_associate`, `dim_promotion` and `dim_traffic_source`), so they reach `fact_delivery` only through `fact_order`. A measure on `fact_delivery` split by one of those columns, or by a column of those tables, shows its grand total on every row. Switch the relationship on inside the measure: `CALCULATE([Your measure], USERELATIONSHIP(fact_delivery[order_id], fact_order[order_id]))`. While it is on, the tables both facts reach (`dim_customer`, `dim_date`, `dim_channel` and `dim_store`) filter `fact_delivery` through the keys of `fact_order`. In this data those keys match the ones `fact_delivery` carries on every row, so nothing else changes.

`fact_return.order_line_id` to `fact_order_line` is inactive, so `fact_order_line` does not filter `fact_return`. `fact_order_line` holds columns that `fact_return` does not carry, such as `first_order_flag`, `design_service_flag`, `basket_type` and `discount_type`. It also reaches tables that `fact_return` has no key to (`dim_associate`, `dim_carrier`, `dim_promotion` and `dim_traffic_source`), so they reach `fact_return` only through `fact_order_line`. A measure on `fact_return` split by one of those columns, or by a column of those tables, shows its grand total on every row. Switch the relationship on inside the measure: `CALCULATE([Your measure], USERELATIONSHIP(fact_return[order_line_id], fact_order_line[order_line_id]))`. While it is on, Power BI gives the path through it priority over the fact's own keys (a path with USERELATIONSHIP outweighs an active one), so every table both facts reach filters `fact_return` through the keys of `fact_order_line` instead of its own. That moves `dim_date` onto `fact_order_line.order_date` instead of `fact_return.return_request_date` (different on 71,917 of 71,917 linked rows) and `dim_distribution_center` onto `fact_order_line.distribution_center_id` instead of `fact_return.receiving_distribution_center_id` (the same on every linked row where both are set; 16,988 linked rows with no `fact_return.receiving_distribution_center_id` count under the `fact_order_line` value instead of under (Blank)). The keys to `dim_customer`, `dim_channel`, `dim_store` and `dim_product` match on every linked row. The 2,656 rows of `fact_return` with no `order_line_id` drop out of any result those tables filter. To keep `fact_return` on its own keys, filter it with TREATAS instead: `CALCULATE([Your measure], TREATAS(CALCULATETABLE(VALUES(fact_order_line[order_line_id]), ALLEXCEPT(fact_order_line, fact_order_line[Column])), fact_return[order_line_id]))`, with the `fact_order_line` column you split by in place of Column. Column can also be a column of a table that reaches `fact_return` only through `fact_order_line`, such as `dim_associate[associate_name]`, because ALLEXCEPT accepts a column of any table that `fact_order_line` looks up through its active keys. TREATAS keeps only the rows of `fact_return` whose `order_line_id` is in the list, so the 2,656 rows with no `order_line_id` fall out of this measure as well, on the total too. The plain measure still counts them.

`fact_return.order_id` to `fact_order` is inactive, so `fact_order` does not filter `fact_return`. `fact_order` holds columns that `fact_return` does not carry, such as `order_status`. A measure on `fact_return` split by one of them shows its grand total on every row. Switch the relationship on inside the measure: `CALCULATE([Your measure], USERELATIONSHIP(fact_return[order_id], fact_order[order_id]))`. While it is on, Power BI gives the path through it priority over the fact's own keys (a path with USERELATIONSHIP outweighs an active one), so every table both facts reach filters `fact_return` through the keys of `fact_order` instead of its own. That moves `dim_date` onto `fact_order.order_date` instead of `fact_return.return_request_date` (different on 71,917 of 71,917 linked rows). The keys to `dim_customer`, `dim_channel` and `dim_store` match on every linked row. The 2,656 rows of `fact_return` with no `order_id` drop out of any result those tables filter. To keep `fact_return` on its own keys, filter it with TREATAS instead: `CALCULATE([Your measure], TREATAS(CALCULATETABLE(VALUES(fact_order[order_id]), ALLEXCEPT(fact_order, fact_order[Column])), fact_return[order_id]))`, with the `fact_order` column you split by in place of Column. TREATAS keeps only the rows of `fact_return` whose `order_id` is in the list, so the 2,656 rows with no `order_id` fall out of this measure as well, on the total too. The plain measure still counts them.

`fact_order` has no key to `dim_product`, `dim_distribution_center`, `dim_carrier`, `dim_category` and `dim_supplier`, but `fact_order_line` reaches them. Each row of `fact_order_line` names its `fact_order` row in `order_id` (the inactive relationship above). To split a measure on `fact_order` by those tables, such as by `dim_product[product_name]`, pass the `fact_order` keys of the `fact_order_line` rows in the filter to `fact_order`: `CALCULATE([Your measure], TREATAS(VALUES(fact_order_line[order_id]), fact_order[order_id]))`. It needs no relationship between the two tables. A `fact_order` row then counts under every value its `fact_order_line` rows carry, so the rows of a split can add up to more than the total, which stays right. That suits a rate, an average or a count of rows; a sum on `fact_order` counts in full under each value, so split a sum with the columns of `fact_order_line` instead where `fact_order_line` has them.

`fact_order_line` has no key to `dim_return_reason`, but `fact_return` reaches it. Each row of `fact_return` names its `fact_order_line` row in `order_line_id` (the inactive relationship above). To split a measure on `fact_order_line` (one built on `first_order_flag`, `design_service_flag`, `made_to_order_flag` and `final_sale_flag`, say) by that table, such as by `dim_return_reason[fault_party]`, pass the `fact_order_line` keys of the `fact_return` rows in the filter to `fact_order_line`: `CALCULATE([Your measure], TREATAS(CALCULATETABLE(VALUES(fact_return[order_line_id]), REMOVEFILTERS(dim_date), REMOVEFILTERS(dim_distribution_center)), fact_order_line[order_line_id]))`. It needs no relationship between the two tables. A `fact_order_line` row then counts under every value its `fact_return` rows carry, so the rows of a split can add up to more than the total, which stays right. That suits a rate, an average or a count of rows; a sum on `fact_order_line` counts in full under each value, so split a sum with the columns of `fact_return` instead where `fact_return` has them. REMOVEFILTERS is there because the two facts reach `dim_date` through `fact_return.return_request_date` and `fact_order_line.order_date`, and `dim_distribution_center` through `fact_return.receiving_distribution_center_id` and `fact_order_line.distribution_center_id`. Those keys can differ on the same row. Without REMOVEFILTERS a filter on those tables would reach the `fact_return` list through its own key as well, and a `fact_order_line` row would count only when its `fact_return` rows fall in the same period or place. With it, such a filter applies through the keys of `fact_order_line` alone.

`fact_delivery` has no key to `dim_product`, `dim_category` and `dim_supplier`, but `fact_order_line` reaches them. Each row of `fact_order_line` names its `fact_delivery` row in `delivery_id`, a column that matches `fact_delivery.delivery_id` although no relationship is declared on it. To split a measure on `fact_delivery` (one built on `on_time_flag`, `days_order_to_delivery`, `days_late` and `survey_rating`, say) by those tables, such as by `dim_product[product_name]`, pass the `fact_delivery` keys of the `fact_order_line` rows in the filter to `fact_delivery`: `CALCULATE([Your measure], TREATAS(VALUES(fact_order_line[delivery_id]), fact_delivery[delivery_id]))`. It needs no relationship between the two tables. A `fact_delivery` row then counts under every value its `fact_order_line` rows carry, so the rows of a split can add up to more than the total, which stays right. That suits a rate, an average or a count of rows; a sum on `fact_delivery` counts in full under each value, so split a sum with the columns of `fact_order_line` instead where `fact_order_line` has them.

## Tableau

Tableau keeps one relationship between any two tables in a data source. If you add a second pair of keys to that relationship, Tableau matches on both pairs at once (this key and that key), which returns far too few rows, so one relationship cannot hold two different keys to the same table as alternatives. Build the model with the steps below instead. They use Tableau relationships (the lines between tables on the logical layer, Tableau 2020.2 or later), so you never pick a join type.

**One data source per fact table.** This works in every Tableau version. For each fact you need, start a new data source, drag the fact onto the canvas first, then drag each table listed under it onto the canvas and relate it on the keys given. Add only the tables you need. Under "Second roles", drag that table onto the canvas once more, rename the copy as shown, and relate the copy on the key given. A copy of the date table for a second date, for example, filters the fact by that date while the first date table filters it by its main date.

### `fact_order`

- `dim_date`: `order_date` = `date`
- `dim_customer`: `customer_id` = `customer_id`
- `dim_channel`: `channel_id` = `channel_id`
- `dim_store`: `attributed_store_id` = `store_id`
- `dim_associate`: `associate_id` = `associate_id`
- `dim_promotion`: `promotion_id` = `promotion_id`
- `dim_traffic_source`: `traffic_source` = `traffic_source`
- `dim_region` (related to `dim_store`): `region_id` = `region_id`
- Second roles:
  - `dim_store (store_id)`, a copy of `dim_store`, related to `fact_order` on `store_id` = `store_id`
- To split `fact_order` by `dim_product`, `dim_distribution_center`, `dim_carrier`, `dim_category` and `dim_supplier`, which only `fact_order_line` reaches, drag `fact_order_line` onto this data source and relate it to `fact_order` on `order_id` = `order_id`. Then relate the tables as you need them: `dim_product` to `fact_order_line` on `product_id` = `product_id`; `dim_distribution_center` to `fact_order_line` on `distribution_center_id` = `distribution_center_id`; `dim_carrier` to `fact_order_line` on `carrier_id` = `carrier_id`; `dim_category` to `dim_product` on `category_id` = `category_id`; `dim_supplier` to `dim_product` on `supplier_id` = `supplier_id`. Relate nothing else to `fact_order_line`: the tables it shares with `fact_order` stay related to `fact_order`. A `fact_order` row then counts under every value its `fact_order_line` rows carry, as in the Power BI note above.

### `fact_order_line`

- `dim_date`: `order_date` = `date`
- `dim_customer`: `customer_id` = `customer_id`
- `dim_channel`: `channel_id` = `channel_id`
- `dim_store`: `attributed_store_id` = `store_id`
- `dim_product`: `product_id` = `product_id`
- `dim_associate`: `associate_id` = `associate_id`
- `dim_distribution_center`: `distribution_center_id` = `distribution_center_id`
- `dim_carrier`: `carrier_id` = `carrier_id`
- `dim_promotion`: `promotion_id` = `promotion_id`
- `dim_traffic_source`: `traffic_source` = `traffic_source`
- `dim_region` (related to `dim_store`): `region_id` = `region_id`
- `dim_category` (related to `dim_product`): `category_id` = `category_id`
- `dim_supplier` (related to `dim_product`): `supplier_id` = `supplier_id`
- Second roles:
  - `dim_store (store_id)`, a copy of `dim_store`, related to `fact_order_line` on `store_id` = `store_id`
  - `dim_store (customer_market_store_id)`, a copy of `dim_store`, related to `fact_order_line` on `customer_market_store_id` = `store_id`
  - `dim_date (promised_date)`, a copy of `dim_date`, related to `fact_order_line` on `promised_date` = `date`
  - `dim_date (dispatch_date)`, a copy of `dim_date`, related to `fact_order_line` on `dispatch_date` = `date`
  - `dim_date (fulfilled_date)`, a copy of `dim_date`, related to `fact_order_line` on `fulfilled_date` = `date`
  - `dim_date (ready_for_pickup_date)`, a copy of `dim_date`, related to `fact_order_line` on `ready_for_pickup_date` = `date`
  - `dim_date (backorder_receipt_date)`, a copy of `dim_date`, related to `fact_order_line` on `backorder_receipt_date` = `date`
- Left out: `order_id` to `fact_order`. This fact carries its own keys to the tables above, so it needs no other fact for them. Open the other fact in its own data source.
- For columns only `fact_order` holds, such as `order_status`, drag `fact_order` onto this data source and relate it to `fact_order_line` on `order_id` = `order_id`. Relate nothing else to it: the tables it shares with `fact_order_line` stay related to `fact_order_line`.
- To split `fact_order_line` by `dim_return_reason`, which only `fact_return` reaches, drag `fact_return` onto this data source and relate it to `fact_order_line` on `order_line_id` = `order_line_id`. Then relate the tables as you need them: `dim_return_reason` to `fact_return` on `return_reason_id` = `return_reason_id`. Relate nothing else to `fact_return`: the tables it shares with `fact_order_line` stay related to `fact_order_line`. A `fact_order_line` row then counts under every value its `fact_return` rows carry, as in the Power BI note above.

### `fact_delivery`

- `dim_customer`: `customer_id` = `customer_id`
- `dim_date`: `order_date` = `date`
- `dim_channel`: `channel_id` = `channel_id`
- `dim_store`: `attributed_store_id` = `store_id`
- `dim_distribution_center`: `distribution_center_id` = `distribution_center_id`
- `dim_carrier`: `carrier_id` = `carrier_id`
- `dim_region` (related to `dim_store`): `region_id` = `region_id`
- Second roles:
  - `dim_store (pickup_store_id)`, a copy of `dim_store`, related to `fact_delivery` on `pickup_store_id` = `store_id`
  - `dim_date (promised_date)`, a copy of `dim_date`, related to `fact_delivery` on `promised_date` = `date`
  - `dim_date (dispatch_date)`, a copy of `dim_date`, related to `fact_delivery` on `dispatch_date` = `date`
  - `dim_date (delivered_date)`, a copy of `dim_date`, related to `fact_delivery` on `delivered_date` = `date`
  - `dim_date (ready_for_pickup_date)`, a copy of `dim_date`, related to `fact_delivery` on `ready_for_pickup_date` = `date`
- Left out: `order_id` to `fact_order`. This fact carries its own keys to the tables above, so it needs no other fact for them. Open the other fact in its own data source.
- For columns only `fact_order` holds, such as `first_order_flag`, `basket_type`, `payment_method` and `design_service_flag`, or for tables `fact_delivery` reaches only through it, such as `dim_associate`, `dim_promotion` and `dim_traffic_source`, drag `fact_order` onto this data source and relate it to `fact_delivery` on `order_id` = `order_id`. Then relate the tables `fact_delivery` has no key to, as you need them: `dim_associate` to `fact_order` on `associate_id` = `associate_id`; `dim_promotion` to `fact_order` on `promotion_id` = `promotion_id`; `dim_traffic_source` to `fact_order` on `traffic_source` = `traffic_source`. Relate nothing else to `fact_order`: the tables it shares with `fact_delivery` stay related to `fact_delivery`.
- To split `fact_delivery` by `dim_product`, `dim_category` and `dim_supplier`, which only `fact_order_line` reaches, drag `fact_order_line` onto this data source and relate it to `fact_delivery` on `delivery_id` = `delivery_id`. Then relate the tables as you need them: `dim_product` to `fact_order_line` on `product_id` = `product_id`; `dim_category` to `dim_product` on `category_id` = `category_id`; `dim_supplier` to `dim_product` on `supplier_id` = `supplier_id`. Relate nothing else to `fact_order_line`: the tables it shares with `fact_delivery` stay related to `fact_delivery`. A `fact_delivery` row then counts under every value its `fact_order_line` rows carry, as in the Power BI note above.

### `fact_return`

- `dim_customer`: `customer_id` = `customer_id`
- `dim_date`: `return_request_date` = `date`
- `dim_channel`: `channel_id` = `channel_id`
- `dim_store`: `attributed_store_id` = `store_id`
- `dim_distribution_center`: `receiving_distribution_center_id` = `distribution_center_id`
- `dim_product`: `product_id` = `product_id`
- `dim_return_reason`: `return_reason_id` = `return_reason_id`
- `dim_region` (related to `dim_store`): `region_id` = `region_id`
- `dim_category` (related to `dim_product`): `category_id` = `category_id`
- `dim_supplier` (related to `dim_product`): `supplier_id` = `supplier_id`
- Second roles:
  - `dim_store (return_store_id)`, a copy of `dim_store`, related to `fact_return` on `return_store_id` = `store_id`
  - `dim_date (order_date)`, a copy of `dim_date`, related to `fact_return` on `order_date` = `date`
  - `dim_date (received_date)`, a copy of `dim_date`, related to `fact_return` on `received_date` = `date`
  - `dim_date (refund_date)`, a copy of `dim_date`, related to `fact_return` on `refund_date` = `date`
- Left out: `order_line_id` to `fact_order_line`, `order_id` to `fact_order`. This fact carries its own keys to the tables above, so it needs no other fact for them. Open the other fact in its own data source.
- For columns only `fact_order_line` holds, such as `first_order_flag`, `design_service_flag`, `basket_type` and `discount_type`, or for tables `fact_return` reaches only through it, such as `dim_associate`, `dim_carrier`, `dim_promotion` and `dim_traffic_source`, drag `fact_order_line` onto this data source and relate it to `fact_return` on `order_line_id` = `order_line_id`. Then relate the tables `fact_return` has no key to, as you need them: `dim_associate` to `fact_order_line` on `associate_id` = `associate_id`; `dim_carrier` to `fact_order_line` on `carrier_id` = `carrier_id`; `dim_promotion` to `fact_order_line` on `promotion_id` = `promotion_id`; `dim_traffic_source` to `fact_order_line` on `traffic_source` = `traffic_source`. Relate nothing else to `fact_order_line`: the tables it shares with `fact_return` stay related to `fact_return`.
- For columns only `fact_order` holds, such as `order_status`, drag `fact_order` onto this data source and relate it to `fact_return` on `order_id` = `order_id`. Relate nothing else to it: the tables it shares with `fact_return` stay related to `fact_return`.

### `fact_store_traffic_daily`

- `dim_store`: `store_id` = `store_id`
- `dim_date`: `date` = `date`
- `dim_region` (related to `dim_store`): `region_id` = `region_id`

### `fact_web_traffic_daily`

- `dim_date`: `date` = `date`
- `dim_channel`: `channel_id` = `channel_id`
- `dim_traffic_source`: `traffic_source` = `traffic_source`

### `fact_inventory_monthly`

- `dim_product`: `product_id` = `product_id`
- `dim_distribution_center`: `distribution_center_id` = `distribution_center_id`
- `dim_date`: `snapshot_month` = `date`
- `dim_category` (related to `dim_product`): `category_id` = `category_id`
- `dim_supplier` (related to `dim_product`): `supplier_id` = `supplier_id`

### `fact_sales_plan_monthly`

- `dim_store`: `store_id` = `store_id`
- `dim_date`: `plan_month` = `date`
- `dim_region` (related to `dim_store`): `region_id` = `region_id`

The steps leave out `dim_region.distribution_center_id` to `dim_distribution_center`, `dim_store.distribution_center_id` to `dim_distribution_center`, `dim_associate.store_id` to `dim_store`, `dim_customer.home_store_id` to `dim_store`, `dim_customer.acquisition_channel_id` to `dim_channel`, `dim_customer.home_region_id` to `dim_region`. They link two dimensions that the facts mostly reach by their own keys, so in a data source they would be a second route to a table, and Tableau keeps one route to each table. To use one, add a copy of the table it points to, as for a second role, and relate the copy to the table the relationship starts from.

**Several facts in one data source (Tableau 2024.2 or later).** A multi-fact relationship model lets several fact tables share dimensions in one data source. Add the facts you need, then relate each fact to its tables with the keys listed for it above, so that a shared table is related to every fact that uses it (`dim_date`, `dim_customer`, `dim_channel`, `dim_store`, `dim_associate`, `dim_promotion`, `dim_traffic_source`, `dim_region`, `dim_product`, `dim_distribution_center`, `dim_carrier`, `dim_category`, `dim_supplier`). Leave out every relationship between two facts. For a column that only another fact holds, or a table that reaches a fact only through another fact, use the per-fact data source above. A copy for a second role is shared the same way: `dim_store (store_id)` relates to `fact_order` and `fact_order_line`; `dim_date (promised_date)` relates to `fact_order_line` and `fact_delivery`; `dim_date (dispatch_date)` relates to `fact_order_line` and `fact_delivery`; `dim_date (ready_for_pickup_date)` relates to `fact_order_line` and `fact_delivery`. In an older version of Tableau, use one data source per fact.
