# Corvellan Home & Living data dictionary

Every table and column in the dataset. Row counts are the rows in this download. Examples are the first distinct values in the file, written as plain text, the way the CSV download writes them (a Parquet reader shows the same values in its own format), and Empty is the share of rows where the column has no value.

## Tables

- [`fact_order`](#fact_order): Order header. Money rolls up from the order's own lines and refunds; status follows its lines.
- [`fact_order_line`](#fact_order_line): One row per product line on an order: its sales, discounts, margin and fulfillment, and the refunds on that line. Returns of orders placed before the window are only in fact_return.
- [`fact_delivery`](#fact_delivery): One row per delivery, parcel shipment or store pickup, rolled up from its order lines.
- [`fact_return`](#fact_return): One row per returned order line, with reason, refund, restocking fee, method and disposition.
- [`fact_store_traffic_daily`](#fact_store_traffic_daily): Door counts, transactions and written sales per store and trading day.
- [`fact_web_traffic_daily`](#fact_web_traffic_daily): Daily website and app sessions, funnel steps, orders and spend by traffic source.
- [`fact_inventory_monthly`](#fact_inventory_monthly): Month-end stock position per stocked product and distribution center.
- [`fact_sales_plan_monthly`](#fact_sales_plan_monthly): Monthly sales plan against actual written sales per store market.
- [`dim_date`](#dim_date): Daily calendar with retail fiscal periods, holidays and showroom closures.
- [`dim_region`](#dim_region): Five operating regions and the distribution center that serves each.
- [`dim_distribution_center`](#dim_distribution_center): Distribution centers that hold stocked furniture and home goods and ship home deliveries. Floor areas are the buildings today: the Central Distribution Center opened at 240,000 square feet in 2009 and was expanded in 2014 and 2019.
- [`dim_store`](#dim_store): Showrooms, flagships, design studios and outlets, with trading dates and the month each became a comparable store (one trading for more than 13 full months).
- [`dim_channel`](#dim_channel): Sales channels an order can be written in.
- [`dim_traffic_source`](#dim_traffic_source): Marketing sources that website and app sessions and orders are attributed to.
- [`dim_carrier`](#dim_carrier): In-house fleet, white glove partners and parcel carriers.
- [`dim_return_reason`](#dim_return_reason): Why customers send merchandise back, and who is at fault.
- [`dim_supplier`](#dim_supplier): Makers that supply Corvellan's private-label assortment.
- [`dim_category`](#dim_category): Merchandise categories rolled up to ten departments.
- [`dim_product`](#dim_product): The private-label assortment: furniture, rugs, lighting, decor, bedding and tabletop.
- [`dim_promotion`](#dim_promotion): The promotional calendar of the two years: sitewide and category sales, app flash sales, Circle member days and a free delivery week each year. Events never overlap. The last row is the next January's Winter Semi-Annual Sale, which opens just after the window: it was already on the calendar when the window closed, so it has no orders, but shoppers hold back for it in late December.
- [`dim_associate`](#dim_associate): Store, contact center and trade desk staff, with hire and exit dates. selling_role_flag marks the roles that write orders; store managers, assistant managers and contact center supervisors write none.
- [`dim_customer`](#dim_customer): Every retail and trade customer who has ever ordered, back to the first store's opening, whether still buying or lapsed. Most customers who joined years ago have no order in the window.

## fact_order

Order header. Money rolls up from the order's own lines and refunds; status follows its lines.

- **One row is:** Customer order
- **Primary key:** `order_id`
- **Rows:** 426,844
- **Joins:** `order_date` to [`dim_date`](#dim_date), `customer_id` to [`dim_customer`](#dim_customer), `channel_id` to [`dim_channel`](#dim_channel), `attributed_store_id` to [`dim_store`](#dim_store), `associate_id` to [`dim_associate`](#dim_associate), `promotion_id` to [`dim_promotion`](#dim_promotion), `traffic_source` to [`dim_traffic_source`](#dim_traffic_source)
- **Inactive joins** (a measure switches one on with USERELATIONSHIP): `store_id` to [`dim_store`](#dim_store)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `order_id` | integer | Order number, assigned in the order the orders were placed: by order date and hour. Orders placed in the same hour have no recorded minute, so their numbers follow no other column. Inactive joins, which a measure switches on with USERELATIONSHIP: order_id on fact_delivery, fact_order_line and fact_return. | `1`, `2`, `3` |  |
| `customer_id` | integer | Customer who placed the order. Joins to dim_customer. | `567152`, `567185`, `476148` |  |
| `customer_type` | text | Retail or Trade, from the customer record. Trade accounts order through the trade desk and also in the showrooms, online and by phone. | `Retail`, `Trade` |  |
| `channel_id` | integer | Channel the order was written in. When a showroom closes, its customers move online and to the contact center: partly when another showroom is a short drive away, almost entirely when the nearest one is hours away. Design studio clients often place the order online after their appointment. Joins to dim_channel. | `2`, `3`, `1` |  |
| `store_id` | integer | Store that wrote a showroom order. Usually the customer's home showroom, but customers also shop at an outlet nearby, at the other store of a two-store metro and while travelling. Customers who live near an outlet write much of their store business there, while their home showroom stays the nearest full-price one (see dim_customer.home_store_id). Null for online, phone and trade desk orders. Its relationship to dim_store is inactive in the model. It equals attributed_store_id on every showroom order and is null on the rest, so switching it on gives the showroom-only view of the active store key. Switch it on in a measure with USERELATIONSHIP(fact_order[store_id], dim_store[store_id]). | `1`, `34`, `29` | 60.4% |
| `attributed_store_id` | integer | Store market the order is credited to: the selling store for showroom orders, otherwise the customer's home showroom. After a store closes, the online, phone and trade desk orders of its customers go to the showroom that took them over (dim_store.fallback_store_id), so Shadyside's customers count at King of Prussia once Shadyside has closed. A customer homed to another market's showroom because their own had not opened yet is credited to their own showroom from the day it opens. Joins to dim_store. | `20`, `27`, `29` |  |
| `order_date` | date | Date the order was placed. Showroom orders fall on days the store is open, trade desk orders on business days, contact center orders on days the center is open, and website and app orders on any day. Joins to dim_date. | `2024-01-01`, `2024-01-02`, `2024-01-03` |  |
| `first_order_flag` | boolean | True for the first-ever order of a customer acquired inside the window. | `true`, `false` |  |
| `traffic_source` | text | Marketing source of the session that placed a website or app order. The Email source and the app's Push and Email source come only from customers who opted in to marketing email. Null for showroom, contact center and trade desk orders. Joins to dim_traffic_source. | `Paid Search`, `Organic Search`, `App Direct` | 51.3% |
| `promotion_id` | integer | Promotion the order redeemed: set when at least one of its lines carries the promotion (a promotional discount, or free white glove delivery on a qualifying order). Null for orders that fell in an event but got nothing from it, including orders from trade accounts whose trade price beat the sale. To compare all orders on event days, including those that did not redeem the event, use the event calendar in dim_date (promotion_id, promotion_phase and the related columns). Joins to dim_promotion. | `1`, `2`, `3` | 66.0% |
| `order_hour_of_day` | integer | Hour the order was placed (0 to 23), local store time. Showroom orders fall inside the selling store's hours that day (dim_store opening hours). The contact center takes calls 8 am to 6 pm on weekdays, 9 am to 5 pm on Saturdays and 10 am to 4 pm on Sundays, and the trade desk works 8 am to 5 pm on weekdays. Showrooms, the contact center and the trade desk all close at 4 pm on Christmas Eve and New Year's Eve. Showrooms are closed on Thanksgiving and Christmas Day, the contact center also on New Year's Day, and the trade desk on those three days and on Memorial Day, Independence Day and Labor Day (on the Monday when the date falls on a Sunday). On the worst storm days a showroom opens late, closes early or stays shut (for example Tampa through Hurricane Milton's landfall), and its orders keep to the hours it traded, as fact_store_traffic_daily.trading_hours shows. Website and app orders come in around the clock. | `0`, `1`, `2` |  |
| `basket_type` | text | Shopping mission behind the order, from the merchandising team's basket model. | `Room Project`, `Soft Goods Refresh`, `Tabletop and Gifting` |  |
| `associate_id` | integer | Associate, agent or trade account manager who wrote the order. Null for website and app orders. Design consultants write most whole-room, bedroom and dining projects, sales associates most single pieces and soft goods. A customer returning to a store usually goes back to the associate who sold to them there before, while that person still works there, and a design project stays with its designer. Every trade firm belongs to one trade account manager's book, which passes to the manager's successor when they leave. Joins to dim_associate. | `344`, `319`, `43` | 48.7% |
| `payment_method` | text | Tender. Corvellan Card is the private-label credit card with promotional financing. Retail tender follows the channel, the size of the purchase and the shopper: younger customers use installments and digital wallets more, older ones and homeowners credit cards and the Corvellan Card. Installment plans need a minimum purchase of $250 in a showroom and $100 online. Trade firms on net terms charge their trade account. | `Corvellan Card`, `Credit Card`, `Digital Wallet` |  |
| `design_service_flag` | boolean | True when the order followed a Corvellan design consultation, an in-home visit or a studio session. Design consultants and Studio Leads run them, so most of their whole-room, bedroom and dining orders carry one and fewer of the single pieces and soft goods they sell; a sales associate now and then rings up a project the design desk planned, and a design studio client often places the order online after the appointment. Never true on orders from trade accounts, because trade firms are designers themselves, or on orders written at an outlet, which has no design consultants. | `false`, `true` |  |
| `sales_tax_rate` | decimal | Combined state and local sales tax rate charged on the order: the combined rate of the customer's home city (dim_customer.home_city) when any part is delivered or shipped, otherwise the rate of the store where the goods were carried out or picked up. New Hampshire and Delaware have none. Zero for trade accounts with a resale certificate on file. A rate: for an effective rate over many orders, divide summed sales_tax_amount by summed written_sales_amount. | `0.06`, `0.0825`, `0.0725` |  |
| `line_count` | integer | Product lines on the order. | `5`, `2`, `3` |  |
| `units` | integer | Units ordered across all lines: the sum of quantity on fact_order_line. | `5`, `3`, `10` |  |
| `gross_sales_amount` | decimal | Units times list price. | `2810.98`, `322.95`, `820.99` |  |
| `discount_amount` | decimal | Discounts taken off list price across all lines, in US dollars. | `0.0`, `58.4`, `164.9` |  |
| `written_sales_amount` | decimal | Merchandise sales after discounts, before returns. Retail calls this written or demand sales. | `2810.98`, `264.55`, `820.99` |  |
| `merchandise_cost_amount` | decimal | Landed cost of the units ordered, in US dollars: the sum of cost_amount on fact_order_line. | `1313.06`, `120.31`, `339.16` |  |
| `delivery_fee_amount` | decimal | Delivery and shipping fees charged on the order, in US dollars. | `249.0`, `0.0`, `199.0` |  |
| `sales_tax_amount` | decimal | Sales tax on the merchandise: written sales times the order's sales_tax_rate, rounded to the cent with half a cent rounded up. | `168.66`, `21.83`, `59.52` |  |
| `order_total_amount` | decimal | What the customer paid: merchandise after discounts, delivery fees and tax. | `3228.64`, `286.38`, `1079.51` |  |
| `refund_amount` | decimal | Merchandise refunds issued for the order's returns by the end of the window. | `0.0`, `176.97`, `82.99` |  |
| `net_sales_amount` | decimal | Written sales less refunds. | `2810.98`, `87.58`, `738.0` |  |
| `open_line_count` | integer | Lines not yet delivered or picked up at the end of the window. | `0`, `1`, `2` |  |
| `returned_line_count` | integer | Lines with a refunded return by the end of the window. | `0`, `1`, `3` |  |
| `returned_units` | integer | Units refunded on the order's returns by the end of the window. | `0`, `3`, `1` |  |
| `order_status` | text | Open while any line is still waiting to be delivered or picked up; otherwise Fulfilled, Partially Returned, or Fully Returned when every unit on the order was refunded. Sort by order_status_sort. | `Fulfilled`, `Partially Returned`, `Fully Returned` |  |
| `order_status_sort` | integer | Sort order for order_status, along the order's life: 1 Open, 2 Fulfilled, 3 Partially Returned, 4 Fully Returned. Sort the status by this column. | `2`, `3`, `4` |  |

## fact_order_line

One row per product line on an order: its sales, discounts, margin and fulfillment, and the refunds on that line. Returns of orders placed before the window are only in fact_return.

- **One row is:** Product line on an order. Each product appears once per order
- **Primary key:** `order_line_id`
- **Rows:** 1,176,361
- **Joins:** `order_date` to [`dim_date`](#dim_date), `customer_id` to [`dim_customer`](#dim_customer), `channel_id` to [`dim_channel`](#dim_channel), `attributed_store_id` to [`dim_store`](#dim_store), `product_id` to [`dim_product`](#dim_product), `associate_id` to [`dim_associate`](#dim_associate), `distribution_center_id` to [`dim_distribution_center`](#dim_distribution_center), `carrier_id` to [`dim_carrier`](#dim_carrier), `promotion_id` to [`dim_promotion`](#dim_promotion), `traffic_source` to [`dim_traffic_source`](#dim_traffic_source)
- **Inactive joins** (a measure switches one on with USERELATIONSHIP): `order_id` to [`fact_order`](#fact_order), `store_id` to [`dim_store`](#dim_store), `customer_market_store_id` to [`dim_store`](#dim_store), `promised_date` to [`dim_date`](#dim_date), `dispatch_date` to [`dim_date`](#dim_date), `fulfilled_date` to [`dim_date`](#dim_date), `ready_for_pickup_date` to [`dim_date`](#dim_date), `backorder_receipt_date` to [`dim_date`](#dim_date)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `order_line_id` | integer | Order line key. Inactive joins, which a measure switches on with USERELATIONSHIP: order_line_id on fact_return. | `1`, `2`, `3` |  |
| `order_id` | integer | Order the line belongs to. Its relationship to fact_order is inactive in the model. Fact to fact, for order header columns. The line carries its own date, customer, channel, store, associate, promotion and traffic_source keys. Switch it on in a measure with USERELATIONSHIP(fact_order_line[order_id], fact_order[order_id]). | `1`, `2`, `3` |  |
| `order_date` | date | Date the order was placed. Joins to dim_date. | `2024-01-01`, `2024-01-02`, `2024-01-03` |  |
| `sales_month` | date | First day of the order month. Use it to group lines by month, or relate order_date to dim_date. Do not join it to plan_month or snapshot_month, because that joins one fact to another; compare monthly facts through dim_date instead. | `2024-01-01`, `2024-02-01`, `2024-03-01` |  |
| `customer_id` | integer | Customer who placed the order. Joins to dim_customer. | `567152`, `567185`, `476148` |  |
| `customer_type` | text | Retail or Trade, from the customer record. Trade accounts order through the trade desk and also in the showrooms, online and by phone. | `Retail`, `Trade` |  |
| `channel_id` | integer | Channel the order was written in. Joins to dim_channel. | `2`, `3`, `1` |  |
| `store_id` | integer | Store that wrote a showroom order. Usually the customer's home showroom, but customers also shop at an outlet nearby, at the other store of a two-store metro and while travelling. Customers who live near an outlet write much of their store business there, while their home showroom stays the nearest full-price one (see dim_customer.home_store_id). Null for online, phone and trade desk orders. Its relationship to dim_store is inactive in the model. It equals attributed_store_id on every showroom order and is null on the rest, so switching it on gives the showroom-only view of the active store key. Switch it on in a measure with USERELATIONSHIP(fact_order_line[store_id], dim_store[store_id]). | `1`, `34`, `29` | 57.7% |
| `attributed_store_id` | integer | Store market the order is credited to: the selling store for showroom orders, otherwise the customer's home showroom. After a store closes, the online, phone and trade desk orders of its customers go to the showroom that took them over (dim_store.fallback_store_id), so Shadyside's customers count at King of Prussia once Shadyside has closed. A customer homed to another market's showroom because their own had not opened yet is credited to their own showroom from the day it opens. Joins to dim_store. | `20`, `27`, `29` |  |
| `traffic_source` | text | Marketing source of the website or app session that placed the order. Joins to dim_traffic_source. Null for other channels. | `Paid Search`, `Organic Search`, `App Direct` | 54.9% |
| `first_order_flag` | boolean | True on lines of a customer's first-ever order, for customers acquired in the window. | `true`, `false` |  |
| `associate_id` | integer | Associate, agent or trade account manager who wrote the order, copied from fact_order.associate_id so associate sales can be cut by product and department. Null for website and app orders. Joins to dim_associate. | `344`, `319`, `43` | 45.1% |
| `design_service_flag` | boolean | True when the order followed a design consultation, an in-home visit or a studio session. Copied from fact_order.design_service_flag. | `false`, `true` |  |
| `basket_type` | text | Shopping mission of the whole order, copied from fact_order.basket_type, the same on every line of the order. Use it to see what each mission holds, for example the category mix of Room Project orders. | `Room Project`, `Soft Goods Refresh`, `Tabletop and Gifting` |  |
| `order_hour_of_day` | integer | Hour the order was placed (0 to 23), local store time, copied from fact_order.order_hour_of_day, the same on every line of the order. | `0`, `1`, `2` |  |
| `product_id` | integer | Product ordered. Joins to dim_product. | `88`, `1977`, `300` |  |
| `line_number` | integer | Position of the line on the order, starting at 1. | `1`, `2`, `3` |  |
| `category_name` | text | Merchandise category of the product. | `Sofas`, `Baskets & Storage`, `Coffee & Side Tables` |  |
| `department_name` | text | Department of the product's category; sort by department_sort. | `Living Room`, `Decor`, `Rugs` |  |
| `list_price` | decimal | Regular price per unit on the order date: dim_product list_price before the product's list_price_change_date and current_list_price from it. Most products made in Asia and part of the rest were repriced on one of the 4 repricing dates of the window's second year (dim_product.list_price_change_date), generally ahead of their suppliers' cost increases (compare dim_product.unit_cost_change_date), so a product can carry two list prices in the window. | `1649.0`, `48.99`, `299.0` |  |
| `unit_cost` | decimal | Landed cost per unit on the order date, in US dollars. In the second year 35 of the 38 suppliers raised their costs, on staggered dates (dim_product.unit_cost_change_date), by most on goods made in China, Vietnam and India. | `818.76`, `18.21`, `128.78` |  |
| `delivery_class` | text | White Glove or Parcel, from the product. | `White Glove`, `Parcel` |  |
| `made_to_order_flag` | boolean | True for pieces built after the order. | `false`, `true` |  |
| `department_sort` | integer | Merchandising order of the product's department, the same as dim_category.department_sort and dim_product.department_sort: 1 Living Room to 10 Kitchen & Tabletop. Sort department_name by this column. | `1`, `8`, `6` |  |
| `quantity` | integer | Units ordered. The order header and the delivery call the same count units, and store traffic calls it units_sold. | `1`, `2`, `3` |  |
| `gross_sales_amount` | decimal | Quantity times list price, in US dollars. | `1649.0`, `48.99`, `299.0` |  |
| `discount_pct` | decimal | Discount off list price as a fraction, for example 0.2 for 20 percent. A ratio: for any total, divide summed discount_amount by summed gross_sales_amount instead of averaging this column. | `0.0`, `0.4`, `0.1` |  |
| `discount_type` | text | Why the line was discounted: Promotion, Trade Pricing, Clearance, Outlet Pricing, Price Adjustment, or No Discount. The largest discount wins and they never stack. Price Adjustment is a 5 or 10 percent courtesy reduction a showroom associate gives on a line with no other discount, outside the outlets. Shadyside's store-closing sale in its last six weeks marks everything it sells as Clearance, at 30 percent deepening to 60 percent in the final days. | `No Discount`, `Clearance`, `Price Adjustment` |  |
| `unit_selling_price` | decimal | Price per unit after the discount, in US dollars. | `1649.0`, `48.99`, `299.0` |  |
| `discount_amount` | decimal | Discount taken off list price for the line, in US dollars. | `0.0`, `58.4`, `164.9` |  |
| `written_sales_amount` | decimal | Line sales after discount, before returns. | `1649.0`, `48.99`, `299.0` |  |
| `cost_amount` | decimal | Landed cost of the units on the line (quantity times unit_cost), in US dollars. Summed over an order it is merchandise_cost_amount on fact_order. | `818.76`, `18.21`, `128.78` |  |
| `merchandise_margin_amount` | decimal | Written sales less cost, in US dollars, before returns. | `830.24`, `30.78`, `170.22` |  |
| `final_sale_flag` | boolean | Made-to-order, clearance and outlet items can be returned only when damaged or defective. | `false`, `true` |  |
| `fulfillment_method` | text | White Glove Delivery, Ship to Home, Store Pickup or Carry Out. | `White Glove Delivery`, `Ship to Home`, `Store Pickup` |  |
| `delivery_id` | integer | Delivery, parcel shipment or pickup that carried the line. Null for carry-out. Matches delivery_id on fact_delivery. That join is not declared, because fact_delivery is built from the lines; for drill-through add it yourself as an inactive many-to-one relationship. | `11`, `23`, `33` | 11.2% |
| `distribution_center_id` | integer | Distribution center that shipped the line. Null for carry-out from store stock. Joins to dim_distribution_center. | `1`, `2`, `3` | 11.2% |
| `carrier_id` | integer | Carrier that delivered the line. Null for carry-out and store pickup. Joins to dim_carrier. | `1`, `4`, `2` | 16.2% |
| `promised_date` | date | Delivery date promised to the customer: the booked date for stocked white glove, the date quoted at order from the supplier's standard lead time for made-to-order, the promise shown at checkout for parcel and pickup, and the order date for carry-out. A delivery with a backordered piece (backorder_flag) is promised from the receipt date the customer was quoted for that piece. Can fall after the window for open orders. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_order_line[promised_date], dim_date[date]). | `2024-01-09`, `2024-01-13`, `2024-01-08` |  |
| `backorder_flag` | boolean | True when the line was taken after its distribution center had sold through the month's stock, so it waited for the next receipt from the supplier. Such lines are promised from the receipt the customer was quoted, and run late when the supplier's receipt slips. The center's month shows as Out of Stock in fact_inventory_monthly while they wait. | `false`, `true` |  |
| `backorder_receipt_date` | date | Date the stock that filled a backordered line arrived at the distribution center from the supplier: a receipt of the product at that center in fact_inventory_monthly (units_received_for_backorders). Null for lines filled from stock, and for backorders still waiting at the end of the window. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_order_line[backorder_receipt_date], dim_date[date]). | `2024-02-05`, `2024-02-07`, `2024-02-09` | 99.1% |
| `backorder_wait_days` | integer | Days a backordered line waited for its stock: backorder_receipt_date less order_date. Null for lines filled from stock, and for backorders still waiting at the end of the window, so an average over the filled backorders leaves out the open waits at the window's end. | `31`, `33`, `35` | 99.1% |
| `dispatch_date` | date | Date the line left the distribution center, for home delivery or for the shuttle to the pickup store. Null for carry-out and for lines not yet dispatched at the end of the window. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_order_line[dispatch_date], dim_date[date]). | `2024-01-06`, `2024-01-02`, `2024-01-11` | 12.6% |
| `ready_for_pickup_date` | date | Date a store pickup line was ready at the store: the next day the center's shuttle runs after the line left the center. The shuttle runs Monday to Saturday, outside the carrier holidays, so a pickup is never ready on a Sunday, though the showrooms trade then. When a storm closed the showroom that day, the pickup is ready on the day it reopens. A pickup's promise is kept at this date, not at collection, so on time at line grain is ready_for_pickup_date on or before promised_date for pickups and fulfilled_date on or before promised_date for home deliveries, the rule fact_delivery.on_time_flag uses. Null for other methods and while the goods are still on the way at the end of the window. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_order_line[ready_for_pickup_date], dim_date[date]). | `2024-01-05`, `2024-01-04`, `2024-01-10` | 95.1% |
| `fulfilled_date` | date | Date the customer received the line: delivery, pickup, or the order date for carry-out. Null while the line is still open at the end of the window. For delivered and picked-up lines it is delivered_date on fact_delivery. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_order_line[fulfilled_date], dim_date[date]). | `2024-01-09`, `2024-01-06`, `2024-01-05` | 1.7% |
| `arrived_damaged_flag` | boolean | True when the item was reported damaged at delivery. | `false`, `true` |  |
| `payment_method` | text | Tender of the whole order, the same on every line of the order and on fact_order.payment_method. | `Corvellan Card`, `Credit Card`, `Digital Wallet` |  |
| `delivery_fee_amount` | decimal | Delivery or shipping fee charged for the line's delivery, shared across its lines by value. White glove is one fee per order: $249, $199 when the customer had joined Corvellan Circle on or before the order date (many join at checkout), and $149 for trade accounts and orders written at an outlet. When the order's made-to-order pieces follow on a second trip, that trip is free, and white glove is free during Free White-Glove Delivery Week on retail orders with $1,999 or more of furniture from the event's eligible departments (Living Room, Bedroom, Dining, Home Office and Outdoor; see dim_promotion.minimum_spend_amount). Parcel shipping is $9.95 on orders under $75 and free for Circle members. | `146.07`, `4.34`, `26.49` |  |
| `promotion_id` | integer | Promotion that priced the line (discount_type Promotion) or waived its white glove delivery fee in Free White-Glove Delivery Week (white glove lines in the event's eligible departments, on orders whose eligible-department spend reaches its minimum_spend_amount). Null for lines that got nothing from an event, including lines whose outlet, clearance or trade price beat the event's discount. To compare all lines on event days, including those that did not redeem the event, use the event calendar in dim_date (promotion_id, promotion_phase and the related columns). Joins to dim_promotion. | `1`, `2`, `3` | 66.4% |
| `customer_market_store_id` | integer | The CRM market showroom for the customer's home city: the full-price showroom whose trade area holds dim_customer.home_city, the same on every line of a customer. It differs from dim_customer.home_store_id only for customers homed to another showroom while their own was not open, and it stays on Shadyside for Shadyside's market after the closure. Its relationship to dim_store is inactive in the model. Facts reach stores through attributed_store_id; use this key for sales by the customer's own market, for example to follow Shadyside's market after it closed. Switch it on in a measure with USERELATIONSHIP(fact_order_line[customer_market_store_id], dim_store[store_id]). | `21`, `27`, `29` |  |
| `sales_tax_rate` | decimal | Combined state and local sales tax rate on the order, the same on every line: the delivery address's rate when any part of the order is delivered or shipped (the combined rate of the customer's home city, dim_customer.home_city; New Hampshire and Delaware have none), otherwise the rate of the store where the goods were carried out or picked up. Zero for trade accounts with a resale certificate on file. | `0.06`, `0.0825`, `0.0725` |  |
| `returned_quantity` | integer | Units with a refunded return by the end of the window. Returns still awaiting pickup or being inspected are not counted yet; fact_return lists them with their return_status. | `0`, `3`, `1` |  |
| `refund_amount` | decimal | Refund issued for the line by the end of the window, in US dollars, after any restocking fee. | `0.0`, `176.97`, `82.99` |  |
| `net_sales_amount` | decimal | Written sales less refunds. | `1649.0`, `48.99`, `299.0` |  |
| `line_status` | text | Open, Fulfilled, Partially Returned or Returned at the end of the window. Sort by line_status_sort. | `Fulfilled`, `Returned`, `Partially Returned` |  |
| `line_status_sort` | integer | Sort order for line_status, along the line's life: 1 Open, 2 Fulfilled, 3 Partially Returned, 4 Returned. Sort the status by this column. | `2`, `4`, `3` |  |

## fact_delivery

One row per delivery, parcel shipment or store pickup, rolled up from its order lines.

- **One row is:** Fulfillment group of an order placed in the window. Carry-out lines have no delivery. Orders placed before 2024 are not in the kit, so their deliveries in early 2024 are not either (see delivered_date)
- **Primary key:** `delivery_id`
- **Rows:** 490,113
- **Joins:** `customer_id` to [`dim_customer`](#dim_customer), `order_date` to [`dim_date`](#dim_date), `channel_id` to [`dim_channel`](#dim_channel), `attributed_store_id` to [`dim_store`](#dim_store), `distribution_center_id` to [`dim_distribution_center`](#dim_distribution_center), `carrier_id` to [`dim_carrier`](#dim_carrier)
- **Inactive joins** (a measure switches one on with USERELATIONSHIP): `order_id` to [`fact_order`](#fact_order), `pickup_store_id` to [`dim_store`](#dim_store), `promised_date` to [`dim_date`](#dim_date), `dispatch_date` to [`dim_date`](#dim_date), `delivered_date` to [`dim_date`](#dim_date), `ready_for_pickup_date` to [`dim_date`](#dim_date)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `delivery_id` | integer | Delivery number: the order number followed by the fulfillment group digit. | `11`, `23`, `31` |  |
| `order_id` | integer | Order the delivery belongs to. Its relationship to fact_order is inactive in the model. Fact to fact. The delivery carries its own date, customer, channel and store keys. Switch it on in a measure with USERELATIONSHIP(fact_delivery[order_id], fact_order[order_id]). | `1`, `2`, `3` |  |
| `customer_id` | integer | Customer who placed the order. Joins to dim_customer. | `567152`, `567185`, `476148` |  |
| `order_date` | date | Date the order was placed. Only orders placed inside the window are in the kit, so the deliveries of orders placed just before it are missing and delivery counts in the window's first months run low. Joins to dim_date. | `2024-01-01`, `2024-01-02`, `2024-01-03` |  |
| `channel_id` | integer | Channel the order was written in. Joins to dim_channel. | `2`, `3`, `1` |  |
| `attributed_store_id` | integer | Store market the order is credited to: the selling store for showroom orders, otherwise the customer's home showroom. After a store closes, the online, phone and trade desk orders of its customers go to the showroom that took them over (dim_store.fallback_store_id), so Shadyside's customers count at King of Prussia once Shadyside has closed. A customer homed to another market's showroom because their own had not opened yet is credited to their own showroom from the day it opens. Joins to dim_store. | `20`, `27`, `29` |  |
| `fulfillment_method` | text | White Glove Delivery, Ship to Home or Store Pickup. | `White Glove Delivery`, `Ship to Home`, `Store Pickup` |  |
| `made_to_order_flag` | boolean | True when the delivery carries made-to-order pieces, which are built after the order. | `false`, `true` |  |
| `delivery_type` | text | White Glove, In Stock; White Glove, Made to Order; Parcel; or Store Pickup. | `White Glove, In Stock`, `Parcel`, `White Glove, Made to Order` |  |
| `distribution_center_id` | integer | Distribution center that shipped the delivery. Joins to dim_distribution_center. | `1`, `2`, `3` |  |
| `carrier_id` | integer | Carrier that made the delivery. Joins to dim_carrier. Null for store pickup. | `1`, `4`, `2` | 5.0% |
| `promised_date` | date | Date promised to the customer when the order was placed. Can fall after the window for open orders. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_delivery[promised_date], dim_date[date]). | `2024-01-09`, `2024-01-13`, `2024-01-08` |  |
| `dispatch_date` | date | Date the goods left the distribution center, for home delivery or for the shuttle to the pickup store. Null when not yet dispatched at the end of the window. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_delivery[dispatch_date], dim_date[date]). | `2024-01-06`, `2024-01-02`, `2024-01-11` | 2.3% |
| `delivered_date` | date | Date the delivery reached the customer or was collected at the store. Null while still open. The same date is fulfilled_date on each of its lines in fact_order_line. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_delivery[delivered_date], dim_date[date]). | `2024-01-09`, `2024-01-06`, `2024-01-13` | 2.6% |
| `ready_for_pickup_date` | date | Date a pickup order was ready at the store, from its lines' ready_for_pickup_date: the next day the center's shuttle runs after the goods left the center. The shuttle runs Monday to Saturday, outside the carrier holidays, so a pickup is never ready on a Sunday, though the showrooms trade then. The customer may collect it later, on any day the store is open. Null for other delivery types, and while the goods are still on the way at the end of the window. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_delivery[ready_for_pickup_date], dim_date[date]). | `2024-01-05`, `2024-01-04`, `2024-01-10` | 95.1% |
| `pickup_store_id` | integer | Showroom where the customer collects a pickup order: the store the order is credited to. It is filled for pickups still waiting at the end of the window too. Pickups are never booked at a showroom due to close before the goods arrive. Its relationship to dim_store is inactive in the model. It equals attributed_store_id on every pickup and is null on home deliveries, so switching it on gives the pickup-only view of the active store key. Switch it on in a measure with USERELATIONSHIP(fact_delivery[pickup_store_id], dim_store[store_id]). | `19`, `8`, `25` | 95.0% |
| `delivery_status` | text | State at the end of the window: Delivered, Picked Up, Ready for Pickup (waiting at the store), In Transit, In Production or Scheduled. Sort by delivery_status_sort. | `Delivered`, `Picked Up`, `In Production` |  |
| `delivery_status_sort` | integer | Sort order for delivery_status, in the order a delivery moves: 1 In Production, 2 Scheduled, 3 In Transit, 4 Ready for Pickup, 5 Delivered, 6 Picked Up. | `5`, `6`, `1` |  |
| `days_order_to_delivery` | integer | Days from order to delivery or collection. Null while the delivery is open. Made-to-order pieces take two to three months, so for orders from the last four months of the window only the fastest have arrived, and the average by order month falls. Chart lead time by delivered month, or leave out the order months that are still open. | `8`, `5`, `12` | 2.6% |
| `days_late` | integer | Days after the promised date: delivery for white glove and parcel, ready at the store for pickup. Zero when on time or early. Null until delivered, or for a pickup until it is ready. | `0`, `1`, `6` | 2.6% |
| `on_time_flag` | boolean | True when the promise was kept: delivered by the promised date, or ready at the store by it for pickup. Null until delivered, or for a pickup until it is ready. | `true`, `false` | 2.6% |
| `line_count` | integer | Order lines in the delivery. | `5`, `2`, `1` |  |
| `units` | integer | Units in the delivery: the sum of quantity on its lines in fact_order_line. | `5`, `1`, `2` |  |
| `merchandise_value` | decimal | Written sales of the lines in the delivery. | `2810.98`, `264.55`, `299.0` |  |
| `delivery_fee_amount` | decimal | Fee charged to the customer for this delivery. | `249.0`, `0.0`, `199.0` |  |
| `damaged_line_count` | integer | Lines reported damaged at delivery. | `0`, `1`, `2` |  |
| `backordered_line_count` | integer | Lines that waited for stock to arrive at the distribution center, because the center had sold through the month's stock when the order was taken (fact_order_line.backorder_flag). The delivery is promised from the receipt the customer was quoted and leaves once every piece is in, so it runs late only when that receipt slips. | `0`, `1`, `2` |  |
| `carrier_cost_amount` | decimal | What the carrier billed, including the month's fuel surcharge. White glove: the contract stop rate, a mileage band by zone, a charge per extra piece and a two-person charge per heavy piece. Parcel: the contract rate stepped up by zone for the first carton, further cartons at a discount and an oversize charge for bulky items. Pickup: the shuttle cost to the store per unit. Null until the delivery is dispatched. | `344.72`, `85.85`, `239.08` | 2.3% |
| `survey_rating` | integer | Post-delivery survey score from 1 to 5, when the customer answered. | `5`, `4`, `3` | 72.8% |

## fact_return

One row per returned order line, with reason, refund, restocking fee, method and disposition.

- **One row is:** Returned order line with a return requested in the window, including returns of orders placed before it, which carry no order line
- **Primary key:** `return_id`
- **Rows:** 74,573
- **Joins:** `customer_id` to [`dim_customer`](#dim_customer), `return_request_date` to [`dim_date`](#dim_date), `channel_id` to [`dim_channel`](#dim_channel), `attributed_store_id` to [`dim_store`](#dim_store), `receiving_distribution_center_id` to [`dim_distribution_center`](#dim_distribution_center), `product_id` to [`dim_product`](#dim_product), `return_reason_id` to [`dim_return_reason`](#dim_return_reason)
- **Inactive joins** (a measure switches one on with USERELATIONSHIP): `order_line_id` to [`fact_order_line`](#fact_order_line), `order_id` to [`fact_order`](#fact_order), `return_store_id` to [`dim_store`](#dim_store), `order_date` to [`dim_date`](#dim_date), `received_date` to [`dim_date`](#dim_date), `refund_date` to [`dim_date`](#dim_date)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `return_id` | integer | Return number, assigned in the order returns were requested. | `1`, `2`, `3` |  |
| `pre_window_order_flag` | boolean | True for a return of an order placed before the window starts. Those orders are not in the kit, so the return has no order or order line, and its refund does not reduce any order in the kit. | `true`, `false` |  |
| `order_line_id` | integer | Order line returned. Null for returns of orders placed before the window (pre_window_order_flag), whose lines are not in the kit. Its relationship to fact_order_line is inactive in the model. Fact to fact, for drill-through to the order line. Report by return date on fact_return's own keys. Switch it on in a measure with USERELATIONSHIP(fact_return[order_line_id], fact_order_line[order_line_id]). | `453`, `481`, `1123` | 3.6% |
| `order_id` | integer | Order the returned line belongs to. Null for returns of orders placed before the window (pre_window_order_flag). Its relationship to fact_order is inactive in the model. Fact to fact, for drill-through to the order. Switch it on in a measure with USERELATIONSHIP(fact_return[order_id], fact_order[order_id]). | `186`, `203`, `436` | 3.6% |
| `customer_id` | integer | Customer returning the item. Joins to dim_customer. | `516310`, `507448`, `302709` |  |
| `order_date` | date | Date of the original order. Before the window starts for a pre-window order. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_return[order_date], dim_date[date]). | `2023-12-17`, `2023-12-02`, `2023-11-28` |  |
| `channel_id` | integer | Channel of the original order. Joins to dim_channel. | `1`, `2`, `4` |  |
| `attributed_store_id` | integer | Store market the order is credited to: the selling store for showroom orders, otherwise the customer's home showroom. After a store closes, the online, phone and trade desk orders of its customers go to the showroom that took them over (dim_store.fallback_store_id), so Shadyside's customers count at King of Prussia once Shadyside has closed. A customer homed to another market's showroom because their own had not opened yet is credited to their own showroom from the day it opens. Joins to dim_store. | `19`, `28`, `1` |  |
| `product_id` | integer | Product returned. Joins to dim_product. | `50`, `2375`, `2120` |  |
| `return_reason_id` | integer | Reason for the return. Joins to dim_return_reason. Wrong item delivered appears only on lines that were delivered or picked up, never on carry-out, and Delivery took too long only on home deliveries that arrived more than three days late. | `6`, `3`, `11` |  |
| `return_request_date` | date | Date the customer asked to return the item. A return brought to a showroom is asked for at the counter, so it never falls on Thanksgiving or Christmas Day, or on a day the weather closed that showroom. Joins to dim_date. | `2024-01-01`, `2024-01-02`, `2024-01-03` |  |
| `days_since_delivery` | integer | Days from delivery or carry-out to the return request. | `9`, `26`, `25` |  |
| `return_window_days` | integer | Return window in days from delivery: 30 days, or the 100-night trial for mattresses. Under the holiday return policy an order placed from November 1 to December 24 can come back until January 31, so its window runs from delivery to that date when that is longer than 30 days. | `39`, `56`, `55` |  |
| `fault_party` | text | Who caused the return: Customer, Corvellan, Supplier or Carrier. | `Customer`, `Corvellan`, `Supplier` |  |
| `return_quantity` | integer | Units returned. Damage claims usually cover one piece of a set. | `1`, `2`, `3` |  |
| `return_merchandise_amount` | decimal | Selling price of the returned units. | `1934.1`, `67.98`, `249.0` |  |
| `restocking_fee_amount` | decimal | 15 percent of the returned value when a retail customer sends back a piece that ships by white glove (dim_product.delivery_class) for a reason of their own (see dim_return_reason.restocking_fee_applies_flag). Parcel items are exempt even when they came on a white glove delivery, and so are mattress trials and trade accounts. | `290.12`, `0.0`, `251.88` |  |
| `return_method` | text | Carrier Pickup, Mail Back or Return to Store. A carrier collects every piece that ships by white glove (dim_product.delivery_class). Parcel items are mailed back or walked into a store, and the closer the customer lives to a store, the more often they walk them in. | `Carrier Pickup`, `Return to Store`, `Mail Back` |  |
| `return_store_id` | integer | Showroom that took the return back: the store the order is credited to. A store that has closed takes nothing back, and the showroom that took over its customers takes back only what a customer living near it brings in. Null for carrier pickups and mailed returns, which go back to a distribution center (see receiving_distribution_center_id). Its relationship to dim_store is inactive in the model. It equals attributed_store_id on every walk-in return. After Shadyside closed, its customers mail their items back or have them collected instead. Switch it on in a measure with USERELATIONSHIP(fact_return[return_store_id], dim_store[store_id]). | `28`, `20`, `18` | 68.5% |
| `receiving_distribution_center_id` | integer | Distribution center that received a carrier pickup or a mailed return. Null for returns taken back at a showroom, which stay in the showroom's own stock. Joins to dim_distribution_center. | `1`, `2`, `3` | 31.5% |
| `received_date` | date | Date the item came back to a store or distribution center. A showroom takes a walk-in return the day it is brought in. A carrier pickup comes back on the fleet's pickup day, Monday to Saturday, usually within a week of the request. A mailed return reaches the center's dock on a weekday, usually one to two weeks after the request. Null while still with the customer. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_return[received_date], dim_date[date]). | `2024-01-06`, `2024-01-01`, `2024-01-11` | 1.3% |
| `refund_date` | date | Date the refund was issued. Null when still pending at the end of the window. Its relationship to dim_date is inactive in the model, like every role-playing date. Switch it on in a measure with USERELATIONSHIP(fact_return[refund_date], dim_date[date]). | `2024-01-09`, `2024-01-01`, `2024-01-16` | 1.6% |
| `return_status` | text | Status at the end of the window: Refunded; Inspecting (received, refund not yet issued); Awaiting Pickup (a carrier pickup not yet collected); or Awaiting Return (a mailed return not yet received at the center). Sort by return_status_sort. | `Refunded`, `Inspecting`, `Awaiting Return` |  |
| `return_status_sort` | integer | Sort order for return_status, in the order a return moves: 1 Awaiting Pickup, 2 Awaiting Return, 3 Inspecting, 4 Refunded. | `4`, `3`, `2` |  |
| `refund_amount` | decimal | Merchandise refund issued, after any restocking fee. Zero until the refund is issued. | `1643.98`, `67.98`, `249.0` |  |
| `disposition` | text | What happened to the returned item, one of: Restocked; Sent to Outlet (furniture only, sold there as open-box); Returned to Vendor (a supplier fault, for credit); Liquidated (sold in bulk to a liquidator); Donated (mattresses, and some damaged small goods); or Pending until it is received and inspected. Damaged furniture goes to the outlet or a liquidator, and damaged small goods to a liquidator or a donation. Items restocked at a distribution center come back into fact_inventory_monthly in the month of the refund. A product discontinued before the refund is never restocked: furniture goes to the outlet and anything else to a liquidator. | `Sent to Outlet`, `Restocked`, `Liquidated` |  |
| `recovery_amount` | decimal | Cost value recovered from the returned units through resale, vendor credit or liquidation. | `570.31`, `22.08`, `86.47` |  |

## fact_store_traffic_daily

Door counts, transactions and written sales per store and trading day.

- **One row is:** Store per day the store traded. Thanksgiving and Christmas Day are closed, and so are the few days a storm closed a store
- **Primary key:** `store_traffic_id`
- **Rows:** 25,186
- **Joins:** `store_id` to [`dim_store`](#dim_store), `date` to [`dim_date`](#dim_date)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `store_traffic_id` | integer | Row key of the store day. | `1`, `2`, `3` |  |
| `store_id` | integer | Store. Joins to dim_store. | `1`, `2`, `3` |  |
| `date` | date | Trading day. Joins to dim_date. | `2024-01-01`, `2024-01-02`, `2024-01-03` |  |
| `store_format` | text | Format of the store: Flagship, Showroom (the standard store), Design Studio or Outlet. The Showroom channel covers orders written in a store of any format. | `Flagship`, `Showroom`, `Outlet` |  |
| `trading_hours` | decimal | Hours the store was open that day, from its opening hours in dim_store for the day of the week. On Christmas Eve and New Year's Eve every store closes at 16:00, and on the Friday after Thanksgiving every store but the design studios opens 2 hours early. On the worst storm days a store opens late or closes early, and a store the weather closed has no row. | `10.0`, `11.0`, `8.0` |  |
| `transactions` | integer | Showroom orders written that day. | `4`, `3`, `6` |  |
| `design_service_orders` | integer | Showroom orders written at the store that day (part of transactions) that followed a design consultation (fact_order.design_service_flag), an in-home visit or a studio session, whichever associate wrote them. A client who orders on the website after a design studio session is not counted here, because that order was not written in the store; fact_order counts it on the studio through attributed_store_id. | `1`, `0`, `2` |  |
| `units_sold` | integer | Units on showroom orders written that day: the sum of units on those fact_order rows. | `16`, `19`, `22` |  |
| `written_sales_amount` | decimal | Written sales of showroom orders that day, in US dollars, after discounts. | `18459.37`, `10661.9`, `12352.5` |  |
| `visitors` | integer | Door count from the entrance sensors. It follows the store's market, the weekday, the season and the events, so conversion moves from day to day and store to store. A design studio works by appointment, so its visitors are mostly booked clients: fewer, spread more evenly over the week, and converting at about 20 to 40 percent by store and month. | `56`, `80`, `85` |  |
| `conversion_rate` | decimal | Transactions divided by visitors for the store day. A ratio: for any total, divide summed transactions by summed visitors instead of summing or averaging this column. | `0.0714`, `0.0375`, `0.0706` |  |
| `average_order_value` | decimal | Written sales divided by transactions, in US dollars. Null on a day with no transactions. A ratio: for any total, divide summed sales by summed transactions instead of summing or averaging this column. | `4614.84`, `3553.97`, `2058.75` | 1.8% |

## fact_web_traffic_daily

Daily website and app sessions, funnel steps, orders and spend by traffic source.

- **One row is:** Day, channel and traffic source
- **Primary key:** `web_traffic_id`
- **Rows:** 6,579
- **Joins:** `date` to [`dim_date`](#dim_date), `channel_id` to [`dim_channel`](#dim_channel), `traffic_source` to [`dim_traffic_source`](#dim_traffic_source)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `web_traffic_id` | integer | Row key of the day, channel and traffic source. | `1`, `2`, `3` |  |
| `date` | date | Day of the sessions. Joins to dim_date. | `2024-01-01`, `2024-01-02`, `2024-01-03` |  |
| `channel_id` | integer | Website (2) or Mobile App (3). Joins to dim_channel. | `2`, `3` |  |
| `traffic_source` | text | Marketing source of the session, as attributed by the web analytics tool (last click). Joins to dim_traffic_source. | `Paid Search`, `Organic Search`, `Paid Social` |  |
| `orders` | integer | Orders placed from the source that day. | `37`, `39`, `13` |  |
| `new_customer_orders` | integer | Orders that were a new customer's first order. | `29`, `25`, `10` |  |
| `written_sales_amount` | decimal | Written sales of those orders, in US dollars, after discounts. | `49217.03`, `51123.08`, `12019.17` |  |
| `sessions` | integer | Website or app sessions from the source. Paid sessions follow media spend; the others follow the season, the weekday and the event calendar. | `3597`, `5943`, `5738` |  |
| `product_view_sessions` | integer | Sessions that viewed at least one product page. | `2118`, `3744`, `2381` |  |
| `add_to_cart_sessions` | integer | Sessions that added at least one item to the cart. | `176`, `248`, `113` |  |
| `checkout_sessions` | integer | Sessions that started checkout. | `72`, `101`, `42` |  |
| `marketing_spend` | decimal | Media spend. Paid search, paid social and app install ads: the day's budget, which rises in the holiday quarter and during events, when each extra dollar buys fewer sessions. Affiliates: commission on the day's sales, 7 to 12 percent by partner mix, with a holiday bonus in November and December. Zero for Organic Search, Direct, Email, App Direct and Push and Email, which carry no media cost. | `6790.01`, `0.0`, `5164.16` |  |

## fact_inventory_monthly

Month-end stock position per stocked product and distribution center.

- **One row is:** Stocked product, distribution center and month, from the launch month to the month a discontinued product's last orders left the center. Made-to-order products are built for each order and hold no stock. Showroom carry-out stock, and returns taken back at a showroom, are held at the stores and are not part of this table
- **Primary key:** `inventory_snapshot_id`
- **Rows:** 127,277
- **Joins:** `product_id` to [`dim_product`](#dim_product), `distribution_center_id` to [`dim_distribution_center`](#dim_distribution_center), `snapshot_month` to [`dim_date`](#dim_date)
- **Balances:** `units_backordered`, `safety_stock_units`, `beginning_on_hand_units`, `ending_on_hand_units`, `units_allocated`, `available_units`, `ending_inventory_cost` are stock levels at a point in time. Add them up across products or places, but across months take the month-end value (or the month-start one for beginning balances), never the sum.

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `inventory_snapshot_id` | integer | Row key of the snapshot. | `1`, `2`, `3` |  |
| `product_id` | integer | Product held in stock. Joins to dim_product. | `1`, `2`, `3` |  |
| `distribution_center_id` | integer | Distribution center holding the stock. Joins to dim_distribution_center. | `1`, `2`, `3` |  |
| `snapshot_month` | date | First day of the month. Stock figures are as of the month's last day, but the row sits on the first, so CLOSINGBALANCEMONTH, LASTDATE and the other functions that read the calendar's last day return blank. Take a month-end balance on the last month that has rows with LASTNONBLANK, as the README's Month-end balances steps show. Joins to dim_date. | `2024-01-01`, `2024-02-01`, `2024-03-01` |  |
| `unit_cost` | decimal | Landed cost per unit in force at month end, in US dollars. In the second year 35 of the 38 suppliers raised their costs, on staggered dates between March and October, so a product's cost steps up at most once, in the month of dim_product.unit_cost_change_date. | `1612.28`, `1734.45`, `1881.07` |  |
| `supplier_lead_time_days` | integer | The supplier's standard lead time in days. Longer lead times need more safety stock. | `38`, `42`, `76` |  |
| `service_level_target` | decimal | The product's stock service level from dim_product: 0.95 for parcel items and 0.90 for white glove furniture. | `0.9`, `0.95` |  |
| `launch_month_flag` | boolean | True in the month the product launched, when it starts with no stock. | `false`, `true` |  |
| `clearance_flag` | boolean | True once the product is marked down for clearance ahead of discontinuation. Planners stop buying stock then: the last stock order lands as the markdown month opens, sized for what the clearance is expected to sell, and after that the center receives stock only for orders that wait for it (units_received_for_backorders). | `false`, `true` |  |
| `target_cover_weeks` | decimal | Weeks of forecast demand the planners aim to hold at month end, on top of safety stock. Lower the month before clearance and zero once clearance starts. | `4.2`, `7.7`, `6.2` |  |
| `units_shipped` | integer | Units that left the center in the month, for home delivery or for the shuttle to a pickup store: the order lines' quantities by dispatch date. Orders placed before 2024 are not in the kit, so their shipments are missing and January and February 2024 run low. | `11`, `8`, `5` |  |
| `units_returned_to_stock` | integer | Returned units inspected and put back into stock at the center in the month: carrier pickups and mailed returns with disposition Restocked, by refund date. | `0`, `1`, `2` |  |
| `units_backordered` | integer | Units on customer orders still waiting at month end for stock to arrive at the center: order lines taken after the center's stock ran out (fact_order_line.backorder_flag) whose backorder_receipt_date falls after the month, or had not come by the end of the window. A month with backordered units ends with no stock available (available_units is zero, so stock_position is Out of Stock): anything still on hand is held for orders already taken (units_allocated). A month-end balance: for a quarter or a year use the last month's value, not a sum over months. | `0`, `1`, `6` |  |
| `units_received_for_backorders` | integer | Units on backordered order lines whose stock arrived from the supplier in the month (fact_order_line.backorder_receipt_date). Part of receipt_units, which is never smaller. | `0`, `1`, `6` |  |
| `safety_stock_units` | integer | Minimum units the planners keep on hand at month end: the service-level factor times the variability of monthly shipments over the supplier's lead time. Zero once the product is in clearance. A month-end balance: for a quarter or a year use the last month's value, not a sum over months. | `5`, `4`, `2` |  |
| `supplier_shortfall_flag` | boolean | True in a month the supplier short-shipped the stock order and delivered only part of it, or none. Shortfalls are mostly events at the supplier that reach most of its products at every center for one to a few months, more often at suppliers with a weaker on-time record and longer lead times and in the autumn freight squeeze. A country's factory shutdown (Lunar New Year in China and Vietnam, Eid in Indonesia and Turkey, Diwali in India, the August close in Europe, the holiday weeks in North America) leaves a gap in the receipts of every supplier in that country one transit time later, deeper at some suppliers than at others. Between events a single item can run short for two months, and the receipts before a stockout fall short of the order as well. Customer orders taken after the stock ran out wait for the next receipt (units_backordered). | `false`, `true` |  |
| `beginning_on_hand_units` | integer | Units on hand at the start of the month: the previous month's ending stock. A month-start balance: for a quarter or a year use the first month's value, not a sum over months. | `16`, `8`, `21` |  |
| `receipt_units` | integer | Units received from suppliers in the month. | `3`, `21`, `6` |  |
| `units_liquidated` | integer | Leftover units of a discontinued product sold to a liquidator once its last orders have shipped. Only in the product's final month at the center; zero otherwise. | `0`, `2`, `5` |  |
| `ending_on_hand_units` | integer | Units on hand at month end: beginning on hand plus receipts and restocked returns, less units shipped and liquidated. It includes the units held for orders already taken (units_allocated); the rest is available_units. A month-end balance: for a quarter or a year use the last month's value, not a sum over months. | `8`, `21`, `22` |  |
| `units_allocated` | integer | Units on hand at month end that are held for customer orders already taken: order lines sold from stock, or backordered and since received, that had not left the center by the month's end (they wait for their white glove route, their carrier, or the rest of their delivery). In a month with orders still waiting for stock (units_backordered), returned pieces put back into stock are held for those orders too. Part of ending_on_hand_units. A month-end balance: for a quarter or a year use the last month's value, not a sum over months. | `3`, `2`, `1` |  |
| `available_units` | integer | Units on hand at month end that are free to sell to a new order: ending_on_hand_units less units_allocated. Zero whenever customer orders are still waiting for stock. A month-end balance: for a quarter or a year use the last month's value, not a sum over months. | `5`, `19`, `15` |  |
| `ending_inventory_cost` | decimal | Ending units valued at the month-end unit_cost, in US dollars. A month-end balance: for a quarter or a year use the last month's value, not a sum over months. | `12898.24`, `33857.88`, `35470.16` |  |
| `forecast_next_month_units` | decimal | Units the planners expect the position to ship in the coming month, the forecast the month's stock order was bought to: the product's run rate over the three months before this one, taken out of season, put back into next month's shipping season. In a position's first three months in the table, the months before it are filled from what the planners knew then: the launch plan of a new product, or for a product already on sale its run rate in the months before the window. | `6.0`, `7.8`, `8.5` |  |
| `weeks_of_supply` | decimal | Available units (free to sell at month end) divided by the forecast weekly demand: forecast_next_month_units over 4.35 weeks. Shown as 52 for a year or more of supply, the way planning reports cap the measure. Null when no demand is forecast. A ratio: for a group of products or centers in one month, sum available_units and divide by summed forecast_next_month_units over 4.35, instead of summing or averaging this column. For a quarter or a year use the last month's balance and forecast (LASTNONBLANK on snapshot_month), because available_units is a month-end balance. | `3.6`, `10.6`, `9.7` | 1.0% |
| `stock_position` | text | Discontinued (the product's final month at the center, once its last orders have shipped and what was left was liquidated), Out of Stock (no units available to sell: available_units is zero, though pieces held for orders already taken may still be on hand), Low (available units below safety stock, or under 2 weeks of supply), Overstock (over 26 weeks of supply, or stock with no demand forecast, with more than three available units above safety stock), or Healthy. Sort by stock_position_sort. | `Healthy`, `Out of Stock`, `Low` |  |
| `stock_position_sort` | integer | Sort order for stock_position, from short to long and then finished: 1 Out of Stock, 2 Low, 3 Healthy, 4 Overstock, 5 Discontinued. | `3`, `1`, `2` |  |

## fact_sales_plan_monthly

Monthly sales plan against actual written sales per store market.

- **One row is:** Store per month the store traded
- **Primary key:** `plan_id`
- **Rows:** 833
- **Joins:** `store_id` to [`dim_store`](#dim_store), `plan_month` to [`dim_date`](#dim_date)
- **Inactive joins** (a measure switches one on with USERELATIONSHIP): `region_id` to [`dim_region`](#dim_region)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `plan_id` | integer | Row key of the plan month. | `1`, `2`, `3` |  |
| `store_id` | integer | Store market the plan is for. Joins to dim_store. | `1`, `2`, `3` |  |
| `plan_month` | date | First day of the plan month. Relates to the date column of dim_date, which holds that first day once. Joins to dim_date. | `2024-01-01`, `2024-02-01`, `2024-03-01` |  |
| `region_id` | integer | Region of the store. Its relationship to dim_region is inactive in the model. The plan reaches regions through dim_store. Switch it on in a measure with USERELATIONSHIP(fact_sales_plan_monthly[region_id], dim_region[region_id]). | `3`, `1`, `2` |  |
| `partial_month_flag` | boolean | True in a month the store opened or closed part way through. | `false`, `true` |  |
| `comp_store_flag` | boolean | True when the store counts in comparable-store sales: open 13 full months, and trading the whole month. A store drops out of comp in the month it closes. | `true`, `false` |  |
| `trading_days` | integer | Days the store was open for trade in the month, one for each of its rows in fact_store_traffic_daily. Fewer in a month it opened or closed, and in a month the weather closed it for a day or more (a hurricane or a snowstorm). The plan does not use this count: it was set before the year, so it is prorated by the days the store was scheduled to trade and does not know about the storms. | `31`, `29`, `30` |  |
| `showroom_sales_amount` | decimal | Written sales of orders taken in the showroom. | `723523.97`, `649034.08`, `981887.11` |  |
| `remote_sales_amount` | decimal | Website, app, contact center and trade sales credited to the store's market. | `721532.08`, `647635.66`, `894264.43` |  |
| `actual_sales_amount` | decimal | Written sales credited to the store market in the month. | `1445056.05`, `1296669.74`, `1876151.54` |  |
| `prior_year_sales_amount` | decimal | Actual sales in the same month a year earlier. In the window's second year it is the store's actual_sales_amount of the first year. In the first year it is the store's actual for the year before the window, from the sales ledger, because the kit's order tables start with the window, so it cannot be rebuilt from them. That year was as uneven month to month as the window's years, so a first-year month can sit well above or below its month a year earlier. Null when the store did not trade that month a year earlier. | `1509264.35`, `1130449.41`, `1809534.21` | 4.0% |
| `plan_sales_amount` | decimal | Sales plan set before the year, in whole thousands of dollars. For a store open a year or more: the same month's actual a year earlier (prior_year_sales_amount), grown by the store's growth target and adjusted for the month's trading days and weekday mix against the year before (the first year's leap day, for example). A second-year month is also raised for the list price changes in force that month and adjusted for sale days that move between months, such as the Thanksgiving weekend, which fell partly in December in the first year and wholly in November in the second. Each sale is planned at the lift it brought the year before, so a deeper or a new event is upside to the plan. A store in its second year is carried up the rest of the ramp that new stores follow. Shadyside's closure was decided before its last year's plan was set, so that plan follows the wind-down the planners scheduled: its website, app, contact center and trade sales are planned as usual, but its showroom gives up 15 percent of a normal month's orders from January 1, because it buys no new stock, until its closing sale over the last 42 days, which is planned at the extra visits it draws and at its markdowns off list price (the gross_sales_amount of its showroom lines in fact_order_line a year earlier). From the month after Shadyside closed, King of Prussia's plan adds 55 percent of Shadyside's sales in the same month a year earlier, the share of its customers' business the planners expected King of Prussia to keep. When a new showroom opens in a market that other stores served until then (Nashville, Raleigh and Salt Lake City), each such store's plan leaves out, from the opening day, what that market bought through it in the same month a year earlier: the website, app, contact center and trade sales credited to it, which move to the new showroom, and 80 percent of its showroom sales, the share the planners expected to move. The market is fact_order_line.customer_market_store_id. The new showroom's own budget already counts those customers, because it is set from its own run rate. A store in its first year: its opening budget, spread over the months by the seasonal shape of the chain's sales, ramped up from about 60 percent of its mature level, and prorated for a month it traded only in part. | `1524000.0`, `1215000.0`, `1968000.0` |  |
| `variance_amount` | decimal | Actual sales less plan, in US dollars. Positive means ahead of plan. | `-78943.95`, `81669.74`, `-91848.46` |  |
| `variance_pct` | decimal | Variance as a fraction of plan, for example 0.05 for 5 percent ahead. Null when the plan is zero. A ratio: for a region or a year, divide summed variance_amount by summed plan_sales_amount instead of summing or averaging this column. | `-0.0518`, `0.0672`, `-0.0467` |  |

## dim_date

Daily calendar with retail fiscal periods, holidays and showroom closures.

- **One row is:** Calendar date over the window, with a whole year either side
- **Primary key:** `date_key`. Other tables join on `date`, not on the primary key; it is unique too.
- **Rows:** 1,461

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `date` | date | Calendar date. Joins to order_date on fact_delivery, fact_order and fact_order_line; snapshot_month on fact_inventory_monthly; return_request_date on fact_return; plan_month on fact_sales_plan_monthly; date on fact_store_traffic_daily and fact_web_traffic_daily. Inactive joins, which a measure switches on with USERELATIONSHIP: promised_date on fact_delivery and fact_order_line; dispatch_date on fact_delivery and fact_order_line; delivered_date on fact_delivery; ready_for_pickup_date on fact_delivery and fact_order_line; fulfilled_date on fact_order_line; backorder_receipt_date on fact_order_line; order_date on fact_return; received_date on fact_return; refund_date on fact_return. | `2023-01-01`, `2023-01-02`, `2023-01-03` |  |
| `date_key` | integer | Date as a number in YYYYMMDD form, for example 20250131. | `20230101`, `20230102`, `20230103` |  |
| `year` | integer | Calendar year. | `2023`, `2024`, `2025` |  |
| `month_num` | integer | Calendar month number, 1 for January to 12 for December. | `1`, `2`, `3` |  |
| `month_name` | text | Month name; sort by month_num. | `January`, `February`, `March` |  |
| `quarter_num` | integer | Calendar quarter, 1 to 4. | `1`, `2`, `3` |  |
| `week_num` | integer | ISO week number, 1 to 53. Weeks start on Monday. | `52`, `1`, `2` |  |
| `day` | integer | Day of the month, 1 to 31. | `1`, `2`, `3` |  |
| `day_of_week` | integer | ISO weekday number: 1 for Monday to 7 for Sunday. | `7`, `1`, `2` |  |
| `day_name` | text | Weekday name; sort by day_of_week. | `Sunday`, `Monday`, `Tuesday` |  |
| `day_short` | text | Three-letter weekday name; sort by day_of_week. | `Sun`, `Mon`, `Tue` |  |
| `day_of_year` | integer | Day number within the calendar year, 1 to 366. | `1`, `2`, `3` |  |
| `is_weekend` | boolean | True on Saturday and Sunday. | `true`, `false` |  |
| `is_weekday` | boolean | True Monday to Friday. | `false`, `true` |  |
| `month_year_id` | integer | Year and month as a number in YYYYMM form. Use it to sort month_year_label. | `202301`, `202302`, `202303` |  |
| `month_year_label` | text | Month and year label, for example Jan 2025; sort by month_year_id. | `Jan 2023`, `Feb 2023`, `Mar 2023` |  |
| `month_start_date` | date | First day of the month. Use it to group daily facts by month; relate plan_month and snapshot_month to the date column instead. | `2023-01-01`, `2023-02-01`, `2023-03-01` |  |
| `quarter_year_id` | integer | Year and quarter as a number in YYYYQ form, for example 20251. Use it to sort quarter_year_label. | `20231`, `20232`, `20233` |  |
| `quarter_year_label` | text | Quarter and year label, for example Q1 2025; sort by quarter_year_id. | `Q1 2023`, `Q2 2023`, `Q3 2023` |  |
| `week_year_id` | integer | ISO year and week as a number in YYYYWW form. Use it to sort week_year_label. Late December days can belong to week 1 of the next ISO year. | `202252`, `202301`, `202302` |  |
| `week_year_label` | text | ISO week label, for example W05 2025; sort by week_year_id. | `W52 2022`, `W01 2023`, `W02 2023` |  |
| `fiscal_year` | integer | Retail fiscal year, February to January, named for the calendar year it ends in. The fiscal year starts in February while the two-year window runs January to December, so the window holds one month of its first fiscal year (January), one whole fiscal year and eleven months of the last (February to December). Compare fiscal years over the same fiscal months, for example with fiscal_month 1 to 11. Corvellan sets its sales plan on calendar years. | `2023`, `2024`, `2025` |  |
| `fiscal_quarter` | integer | Quarter of the fiscal year, 1 to 4. Q1 is February to April. | `4`, `1`, `2` |  |
| `fiscal_month` | integer | Month of the fiscal year, 1 for February to 12 for January. Each is a whole calendar month; for 4-5-4 periods of whole retail weeks use retail_period. | `12`, `1`, `2` |  |
| `fiscal_year_label` | text | Fiscal year label, for example FY2025 for February 2024 to January 2025. Only the middle fiscal year of the window is complete: the first holds one month and the last eleven, so compare like fiscal months across years. | `FY2023`, `FY2024`, `FY2025` |  |
| `fiscal_period_sort` | integer | Fiscal year and period as a number in YYYYPP form, for example 202501 for February 2024. Use it to sort fiscal_period_label. | `202312`, `202401`, `202402` |  |
| `fiscal_period_label` | text | Fiscal period label, for example FY2025 P01 for February 2024. Each fiscal period is one whole calendar month, so the monthly plan and inventory facts fall in exactly one period. Sort by fiscal_period_sort. | `FY2023 P12`, `FY2024 P01`, `FY2024 P02` |  |
| `fiscal_quarter_sort` | integer | Fiscal year and quarter as a number in YYYYQ form, for example 20251 for February to April 2024. Use it to sort fiscal_quarter_label. | `20234`, `20241`, `20242` |  |
| `fiscal_quarter_label` | text | Fiscal quarter label, for example FY2025 Q1 for February to April 2024. Sort by fiscal_quarter_sort. | `FY2023 Q4`, `FY2024 Q1`, `FY2024 Q2` |  |
| `fiscal_month_name` | text | Month name in fiscal order, February first. It holds the same names as month_name, so sort it by fiscal_month to lay out a fiscal year from February to January. | `January`, `February`, `March` |  |
| `fiscal_week_year` | integer | Fiscal year the date's retail week belongs to. It equals fiscal_year except for up to three days at the turn of the year, when a week that straddles February 1 belongs to the year that holds its Wednesday. Use it with fiscal_week. | `2023`, `2024`, `2025` |  |
| `fiscal_week` | integer | Retail week of the fiscal year, 1 to 52, or 53 in a long year. Weeks run Sunday to Saturday and belong to the fiscal year that holds their Wednesday, so the year ends on the Saturday nearest January 31, as in the standard 4-5-4 retail calendar, and week N lines up with week N of the year before. Pair it with fiscal_week_year, which can differ from fiscal_year for up to three days around February 1. fiscal_month stays whole calendar months; retail_period groups these weeks into 4-5-4 periods. | `49`, `50`, `51` |  |
| `fiscal_week_sort` | integer | Fiscal week year and week as a number in YYYYWW form. Use it to sort fiscal_week_label. | `202349`, `202350`, `202351` |  |
| `fiscal_week_label` | text | Retail week label, for example FY2025 W01 for the week of Sunday 4 February 2024. Sort by fiscal_week_sort. | `FY2023 W49`, `FY2023 W50`, `FY2023 W51` |  |
| `retail_period` | integer | Retail period of the 4-5-4 calendar, 1 to 12, built from fiscal_week. Each 13-week quarter splits into periods of 4, 5 and 4 weeks, so period 1 is weeks 1 to 4, period 2 weeks 5 to 9 and period 3 weeks 10 to 13. Week 53 belongs to period 12, which then has 5 weeks. Pair it with fiscal_week_year. A retail period holds whole weeks, so unlike fiscal_month it starts and ends a few days away from the calendar month it is named for. | `12`, `1`, `2` |  |
| `retail_period_name` | text | Month a retail period is named for, February for period 1 to January for period 12. Sort by retail_period. | `January`, `February`, `March` |  |
| `retail_quarter` | integer | Retail quarter of the 4-5-4 calendar, 1 to 4: three retail periods and 13 weeks, or 14 in the fourth quarter of a 53-week year. Pair it with fiscal_week_year. | `4`, `1`, `2` |  |
| `retail_period_sort` | integer | Retail year and period as a number in YYYYPP form, for example 202501 for the first retail period of FY2025. Use it to sort retail_period_label. The same period last year is this value minus 100. | `202312`, `202401`, `202402` |  |
| `retail_period_label` | text | Retail period label, for example FY2025 P01 Feb for the four weeks from Sunday 4 February 2024. Sort by retail_period_sort. | `FY2023 P12 Jan`, `FY2024 P01 Feb`, `FY2024 P02 Mar` |  |
| `is_week_53` | boolean | True on the seven days of a 53rd retail week. A 4-5-4 year gains one about every five or six years so that it keeps ending near January 31. The week has no match in the year before, so leave it out of week-by-week comparisons or report it on its own. | `false`, `true` |  |
| `us_holiday_name` | text | Official name of the US federal holiday, with (observed) on the weekday off for a holiday that falls on a weekend. A weekend holiday keeps its name on its own date too, where is_us_holiday is false. Null on other days. Presidents Day, as the promotions call it, carries its official name, Washington's Birthday. | `New Year's Day`, `New Year's Day (observed)`, `Martin Luther King Jr. Day` | 96.8% |
| `is_us_holiday` | boolean | True on the weekday a US federal holiday is observed as a day off: the holiday itself when it falls on a weekday, or the Friday before a Saturday holiday and the Monday after a Sunday one. Each holiday is flagged on one day a year, and never on a weekend. | `false`, `true` |  |
| `showrooms_closed_flag` | boolean | True on Thanksgiving Day and Christmas Day, when every showroom is closed. Online ordering stays open. | `false`, `true` |  |
| `retail_season` | text | Merchandising season used in planning; sort by retail_season_sort. | `Winter Clearance`, `Spring and Outdoor`, `Summer` |  |
| `retail_season_sort` | integer | Sort order for retail_season: 1 Winter Clearance to 5 Holiday. | `1`, `2`, `3` |  |
| `in_analysis_window_flag` | boolean | True for the two years every fact covers (2024 and 2025 as shipped). The calendar also holds a year either side for the order dates of carried-in returns and for promised dates after the window. | `false`, `true` |  |
| `promotion_id` | integer | Promotional event running on the day, from dim_promotion. Events never overlap, so a day holds one at most. Null on days without an event. It is a plain attribute with no relationship to dim_promotion, because fact_order already joins dim_promotion and a second path would make the model ambiguous. Use it to compare every order, session and store visit on event days, whether or not the order redeemed the event: fact_order.promotion_id is set only on orders that did. | `1`, `2`, `3` | 77.9% |
| `promotion_event_name` | text | Name of the day's event without its year, for example Memorial Day Sale, so the same event lines up across years. Null on days without an event. Sort by promotion_event_sort. | `Winter Semi-Annual Sale`, `App Exclusive: Bedding and Bath Flash Sale` | 77.9% |
| `promotion_event_sort` | integer | Calendar order of promotion_event_name, from the January sale to the holiday events: 1 Winter Semi-Annual Sale, 2 App Exclusive: Bedding and Bath Flash Sale, 3 Presidents Day Furniture Sale, 4 Free White-Glove Delivery Week, 5 App Exclusive: Spring Decor Flash Sale, 6 Outdoor Kickoff, 7 Spring Refresh Event, 8 App Exclusive: Rug Flash Sale, 9 Memorial Day Sale, 10 Circle Member Days, June, 11 Summer Semi-Annual Sale, 12 Home Office Event, 13 App Exclusive: Lighting Flash Sale, 14 Labor Day Sale, 15 Circle Member Days, September, 16 Friends & Family Event, 17 App Exclusive: Fall Tabletop Flash Sale, 18 Bedroom Event, 19 App Exclusive: Holiday Decor Flash Sale, 20 Black Friday Week Sale, 21 Holiday Gifting Event. Null on days without an event. | `1`, `2`, `3` | 77.9% |
| `promotion_type` | text | Kind of event running on the day: Sitewide Percent, Category Percent, Free Delivery, Loyalty Event or App Flash. App Flash events are for app orders only and Loyalty Events for Circle members; the others are open to every channel. Null on days without an event. | `Sitewide Percent`, `App Flash`, `Category Percent` | 77.9% |
| `promotion_day_flag` | boolean | True on a day when any promotional event runs, including app-only and members-only events. | `false`, `true` |  |
| `promotion_phase` | text | Where the day sits against the sale calendar: Before Event (the 10 days before an all-channel sale), Event Day (the sale or another event runs), After Event (the 7 days after one) or Regular Day. Shoppers hold back before a sale and have bought ahead after it, so orders dip on the days around it. Only sales that include furniture move demand this way: app-only and members-only events, and the Spring Refresh and Holiday Gifting events on decor, bedding and tabletop, have no Before or After days. Such an event does not interrupt a sale's Before or After days either: an app flash sale on the third day before Memorial Day is a Before Event day of the Memorial Day Sale, with promotion_id naming the flash sale and phase_promotion_id the Memorial Day Sale. Outside any sale's window such an event is an Event Day of its own. The phase is a calendar label, so it runs the same way on the days outside the window: late December 2023 is Before Event for the January 2024 sale, and the January 2026 sale in dim_promotion has its Before Event and After Event days too. A day near two events takes the nearer one, and a tie goes to the event that has just ended. phase_promotion_id names the event. Sort by promotion_phase_sort. | `Regular Day`, `Before Event`, `Event Day` |  |
| `promotion_phase_sort` | integer | Sort order for promotion_phase, in the order the days run: 1 Before Event, 2 Event Day, 3 After Event, 4 Regular Day. | `4`, `1`, `2` |  |
| `phase_promotion_id` | integer | The event the day's promotion_phase belongs to: the event running on an Event Day, and the event a Before Event or After Event day sits before or after. Null on Regular Days. Like promotion_id it is a plain attribute that matches dim_promotion.promotion_id, with no relationship. Use it to chart one sale's days before, during and after. | `1`, `3`, `4` | 57.3% |
| `phase_event_name` | text | Name without its year of the event in phase_promotion_id, so the days around the same event line up across years. Null on Regular Days. Sort by phase_event_sort. | `Winter Semi-Annual Sale`, `Presidents Day Furniture Sale`, `Free White-Glove Delivery Week` | 57.3% |
| `phase_event_sort` | integer | Calendar order of phase_event_name, the same numbers as promotion_event_sort. Null on Regular Days. | `1`, `3`, `4` | 57.3% |
| `days_from_event_start` | integer | Days from the first day of the event in phase_promotion_id: negative on Before Event days (-1 is the eve of the sale), 0 on its first day, and counting on through the event and its After Event days. Null on Regular Days. Use it to line up the days around several sales on one axis, with phase_event_label or phase_event_year in the legend and never year: the Before Event days of a January sale fall in the December before, so a legend by year would mix two sales. | `-10`, `-9`, `-8` | 57.3% |
| `phase_event_label` | text | The event in phase_promotion_id with its year, for example Winter Semi-Annual Sale 2025: dim_promotion.promotion_name of that event. Each label is one occurrence of one event, so to chart one sale's days before, during and after, filter on it and put days_from_event_start on the axis; to compare years of the same sale, filter on phase_event_name and put this label in the legend. Null on Regular Days. Sort by phase_promotion_id. | `Winter Semi-Annual Sale 2024`, `Presidents Day Furniture Sale 2024` | 57.3% |
| `phase_event_year` | integer | Year in the name of the event in phase_promotion_id. On the shipped dates it is also the year the event's first day falls in. After a date shift an early-January sale can open in late December, for example on December 31 after a shift by whole weeks; its days then keep the year of its name, which stays the same as in dim_promotion.promotion_name. Every Before Event, Event Day and After Event day of one sale carries the same year, including the December days before a January sale. Null on Regular Days. With phase_event_name it names one occurrence of an event. | `2024`, `2025`, `2026` | 57.3% |

## dim_region

Five operating regions and the distribution center that serves each.

- **One row is:** Region
- **Primary key:** `region_id`
- **Rows:** 5
- **Inactive joins** (a measure switches one on with USERELATIONSHIP): `distribution_center_id` to [`dim_distribution_center`](#dim_distribution_center)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `region_id` | integer | Region key. Joins to region_id on dim_store. Inactive joins, which a measure switches on with USERELATIONSHIP: home_region_id on dim_customer; region_id on fact_sales_plan_monthly. | `1`, `2`, `3` |  |
| `region_name` | text | Operating region name. | `Northeast`, `Southeast`, `Central` |  |
| `distribution_center_id` | integer | Distribution center that serves home deliveries in the region. Its relationship to dim_distribution_center is inactive in the model. Facts reach distribution centers directly; dim_region also names the center. Switch it on in a measure with USERELATIONSHIP(dim_region[distribution_center_id], dim_distribution_center[distribution_center_id]). | `1`, `2`, `3` |  |
| `linehaul_days` | integer | Typical days to move a white-glove order from the center to the region's delivery hub. | `1`, `2`, `3` |  |
| `distribution_center_name` | text | Name of the distribution center that serves the region. | `Eastern Distribution Center`, `Central Distribution Center`, `Western Distribution Center` |  |

## dim_distribution_center

Distribution centers that hold stocked furniture and home goods and ship home deliveries. Floor areas are the buildings today: the Central Distribution Center opened at 240,000 square feet in 2009 and was expanded in 2014 and 2019.

- **One row is:** Distribution center
- **Primary key:** `distribution_center_id`
- **Rows:** 3

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `distribution_center_id` | integer | Distribution center key. Joins to distribution_center_id on fact_delivery, fact_inventory_monthly and fact_order_line; receiving_distribution_center_id on fact_return. Inactive joins, which a measure switches on with USERELATIONSHIP: distribution_center_id on dim_region and dim_store. | `1`, `2`, `3` |  |
| `distribution_center_code` | text | Three-letter center code. | `EDC`, `CDC`, `WDC` |  |
| `distribution_center_name` | text | Distribution center name. | `Eastern Distribution Center`, `Central Distribution Center`, `Western Distribution Center` |  |
| `city` | text | City the center is in. | `Carlisle`, `Joliet`, `Reno` |  |
| `state` | text | Two-letter state the center is in. | `PA`, `IL`, `NV` |  |
| `opened_date` | date | Date the center started shipping. | `2012-02-13`, `2009-02-23`, `2015-04-20` |  |
| `warehouse_square_feet` | integer | Warehouse floor area in square feet. | `640000`, `720000`, `510000` |  |
| `regions_served` | text | Regions whose home deliveries the center ships, separated by commas. | `Northeast, Southeast`, `Central, South Central`, `West` |  |

## dim_store

Showrooms, flagships, design studios and outlets, with trading dates and the month each became a comparable store (one trading for more than 13 full months).

- **One row is:** Store
- **Primary key:** `store_id`
- **Rows:** 36
- **Joins:** `region_id` to [`dim_region`](#dim_region)
- **Inactive joins** (a measure switches one on with USERELATIONSHIP): `distribution_center_id` to [`dim_distribution_center`](#dim_distribution_center)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `store_id` | integer | Store key. Joins to attributed_store_id on fact_delivery, fact_order, fact_order_line and fact_return; store_id on fact_sales_plan_monthly and fact_store_traffic_daily. Inactive joins, which a measure switches on with USERELATIONSHIP: store_id on dim_associate, fact_order and fact_order_line; home_store_id on dim_customer; pickup_store_id on fact_delivery; customer_market_store_id on fact_order_line; return_store_id on fact_return. | `1`, `2`, `3` |  |
| `store_code` | text | Short store code used in reports and on associate records. | `CHI-LP`, `OAK-BRK`, `MSP-EDN` |  |
| `store_name` | text | Store name. | `Corvellan Lincoln Park`, `Corvellan Oak Brook`, `Corvellan Edina` |  |
| `city` | text | City the store is in. | `Chicago`, `Oak Brook`, `Edina` |  |
| `state` | text | Two-letter state the store is in. | `IL`, `MN`, `OH` |  |
| `region_id` | integer | Region the store belongs to. Joins to dim_region. | `3`, `1`, `2` |  |
| `region_name` | text | Name of the store's region. | `Central`, `Northeast`, `Southeast` |  |
| `store_format` | text | Flagship, Showroom (the standard store), Design Studio (small urban, appointment-led, no carry-out) or Outlet. The Showroom channel covers orders written in a store of any format. | `Flagship`, `Showroom`, `Outlet` |  |
| `selling_square_feet` | integer | Selling floor area in square feet. | `36500`, `21800`, `18400` |  |
| `center_type` | text | Kind of shopping location, for example Lifestyle Center, Street Retail or Outlet Center. | `Street Retail`, `Lifestyle Center`, `Outlet Center` |  |
| `open_date` | date | First trading day. | `2009-04-18`, `2011-10-08`, `2012-05-05` |  |
| `close_date` | date | Last trading day for a store that closed. Null while the store trades. | `2025-06-29` | 97.2% |
| `comp_start_date` | date | First month the store counts as a comparable store: the month after its first 13 full calendar months of trading. A store that opened on 16 March 2024 has its first full month in April 2024 and is comparable from May 2025. | `2010-06-01`, `2012-12-01`, `2013-07-01` |  |
| `lifecycle_stage` | text | Where the store stood over the two analysis years: Mature (open and comparable for the whole window), Opened in Window (opened during the window) or Closed in Window (closed during the window). Every store that opened before the window had traded long enough to be comparable on its first day. Sort by lifecycle_stage_sort. | `Mature`, `Closed in Window`, `Opened in Window` |  |
| `lifecycle_stage_sort` | integer | Sort order for lifecycle_stage, in the order a store moves through them: 1 Opened in Window, 2 Mature, 3 Closed in Window. | `2`, `3`, `1` |  |
| `market_weight` | decimal | Relative size of the store's trade area, from the real-estate model used to site it. | `1.55`, `1.2`, `1.0` |  |
| `sales_tax_rate` | decimal | Combined state, county and city sales tax rate in the store's city. It is charged on carry-out and pickup orders at this store and on deliveries to homes in its city. A rate: do not sum it. | `0.1025`, `0.07`, `0.08025` |  |
| `fallback_store_id` | integer | Showroom that took over the customers of a closed store: King of Prussia for Shadyside. Null for every store that has not closed. | `12` | 97.2% |
| `weekday_open_hour` | integer | Hour the store opens on Monday to Friday, on the 24-hour clock in local time. Hours follow the format and the kind of center. On the Friday after Thanksgiving every store but the design studios opens two hours early, and on Christmas Eve and New Year's Eve every store closes at 16:00. | `10`, `11` |  |
| `weekday_close_hour` | integer | Hour the store closes on Monday to Friday, on the 24-hour clock in local time. Hours follow the format and the kind of center. On the Friday after Thanksgiving every store but the design studios opens two hours early, and on Christmas Eve and New Year's Eve every store closes at 16:00. | `20`, `21`, `19` |  |
| `saturday_open_hour` | integer | Hour the store opens on Saturday, on the 24-hour clock in local time. Hours follow the format and the kind of center. On the Friday after Thanksgiving every store but the design studios opens two hours early, and on Christmas Eve and New Year's Eve every store closes at 16:00. | `10` |  |
| `saturday_close_hour` | integer | Hour the store closes on Saturday, on the 24-hour clock in local time. Hours follow the format and the kind of center. On the Friday after Thanksgiving every store but the design studios opens two hours early, and on Christmas Eve and New Year's Eve every store closes at 16:00. | `21`, `19`, `18` |  |
| `sunday_open_hour` | integer | Hour the store opens on Sunday, on the 24-hour clock in local time. Hours follow the format and the kind of center. On the Friday after Thanksgiving every store but the design studios opens two hours early, and on Christmas Eve and New Year's Eve every store closes at 16:00. | `11`, `10`, `12` |  |
| `sunday_close_hour` | integer | Hour the store closes on Sunday, on the 24-hour clock in local time. Hours follow the format and the kind of center. On the Friday after Thanksgiving every store but the design studios opens two hours early, and on Christmas Eve and New Year's Eve every store closes at 16:00. | `19`, `18`, `17` |  |
| `by_appointment_flag` | boolean | True for the design studios, which sell mainly through booked design consultations and keep short walk-in hours. | `false`, `true` |  |
| `distribution_center_id` | integer | Distribution center that serves the store's region. Its relationship to dim_distribution_center is inactive in the model. Facts reach distribution centers directly; use for store-to-center views. Switch it on in a measure with USERELATIONSHIP(dim_store[distribution_center_id], dim_distribution_center[distribution_center_id]). | `2`, `1`, `3` |  |

## dim_channel

Sales channels an order can be written in.

- **One row is:** Sales channel
- **Primary key:** `channel_id`
- **Rows:** 5

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `channel_id` | integer | Channel key. Joins to channel_id on fact_delivery, fact_order, fact_order_line, fact_return and fact_web_traffic_daily. Inactive joins, which a measure switches on with USERELATIONSHIP: acquisition_channel_id on dim_customer. | `1`, `2`, `3` |  |
| `channel_name` | text | Showroom, Website, Mobile App, Contact Center or Trade Desk. | `Showroom`, `Website`, `Mobile App` |  |
| `channel_type` | text | Store, Digital or Assisted. | `Store`, `Digital`, `Assisted` |  |
| `launch_year` | integer | Year the channel started taking orders. | `2009`, `2014`, `2021` |  |
| `channel_description` | text | What orders in the channel are. | `Orders written in a showroom, design studio or outlet. Showrooms are closed on Thanksgiving and Christmas Day and close at 4 pm on Christmas Eve and New Year's Eve.` |  |

## dim_traffic_source

Marketing sources that website and app sessions and orders are attributed to.

- **One row is:** Traffic source
- **Primary key:** `traffic_source`
- **Rows:** 9

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `traffic_source` | text | Marketing source of a website or app session, as attributed by the web analytics tool (last click). Each source belongs to one channel. Joins to traffic_source on fact_order, fact_order_line and fact_web_traffic_daily. | `Paid Search`, `Organic Search`, `Paid Social` |  |
| `traffic_source_sort` | integer | Display order of the sources, website sources first. Use it to sort traffic_source. | `1`, `2`, `3` |  |
| `source_channel_name` | text | Channel whose sessions the source brings: Website or Mobile App. It always matches dim_channel.channel_name on the fact rows of the source, so slice the facts by dim_channel and use this column to group the sources themselves, for example in a source list or hierarchy. | `Website`, `Mobile App` |  |
| `paid_media_flag` | boolean | True for the sources Corvellan pays for: paid search, paid social and app install ads by the click, and affiliates as a commission on sales. Their cost is marketing_spend in fact_web_traffic_daily. | `true`, `false` |  |
| `paid_or_organic` | text | Paid for the sources with marketing spend, Organic for the unpaid ones (search results, direct visits and Corvellan's own email and push messages). | `Paid`, `Organic` |  |
| `channel_group` | text | Marketing channel group: Search (paid and organic search), Social, Owned Messaging (email and push), Direct (website and app), Partners and App Install. | `Search`, `Social`, `Owned Messaging` |  |
| `traffic_source_description` | text | What the source covers. | `Sponsored listings on search engines, paid per click.`, `Unpaid search engine results.` |  |

## dim_carrier

In-house fleet, white glove partners and parcel carriers.

- **One row is:** Carrier
- **Primary key:** `carrier_id`
- **Rows:** 5

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `carrier_id` | integer | Carrier key. Joins to carrier_id on fact_delivery and fact_order_line. | `1`, `2`, `3` |  |
| `carrier_name` | text | Carrier name. Corvellan Delivery Fleet is the company's own fleet. | `Corvellan Delivery Fleet`, `Velloway Home Delivery`, `Brannoch Final Mile` |  |
| `service_level` | text | White Glove (two-person delivery and setup) or Parcel. | `White Glove`, `Parcel` |  |
| `carrier_type` | text | In-House or Partner. | `In-House`, `Partner` |  |
| `contracted_cost_per_stop` | decimal | Base contracted rate per stop before mileage, extra pieces, two-person handling and fuel surcharge. For a parcel carrier it is the first-carton rate to the nearest zone, and farther zones bill more. | `148.0`, `176.0`, `162.0` |  |
| `contract_damage_allowance_pct` | decimal | Damage rate per delivered item written into the carrier contract before penalties apply. | `0.022`, `0.031`, `0.047` |  |

## dim_return_reason

Why customers send merchandise back, and who is at fault.

- **One row is:** Return reason
- **Primary key:** `return_reason_id`
- **Rows:** 12

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `return_reason_id` | integer | Return reason key. Joins to return_reason_id on fact_return. | `1`, `2`, `3` |  |
| `return_reason` | text | Reason the customer gave, for example Arrived damaged or Changed my mind. | `Arrived damaged`, `Manufacturing defect`, `Color or finish not as pictured` |  |
| `reason_group` | text | Group of the reason, for example Condition, Fit, Preference or Fulfillment. | `Condition`, `Expectation`, `Fit` |  |
| `fault_party` | text | Who caused the return: Customer, Corvellan, Supplier or Carrier. | `Carrier`, `Supplier`, `Corvellan` |  |
| `restocking_fee_applies_flag` | boolean | True for the customer reasons that carry the 15 percent restocking fee: did not fit, comfort, changed my mind and a better price. The fee is charged only on white glove items returned by retail customers, and never on a mattress trial. | `false`, `true` |  |

## dim_supplier

Makers that supply Corvellan's private-label assortment.

- **One row is:** Supplier
- **Primary key:** `supplier_id`
- **Rows:** 38

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `supplier_id` | integer | Supplier key. Joins to supplier_id on dim_product. | `1`, `2`, `3` |  |
| `supplier_code` | text | Vendor number in the buying system. | `V1034`, `V1065`, `V1095` |  |
| `supplier_name` | text | Supplier name. | `Haverlin Upholstery Works`, `Tolland Ridge Furniture`, `Brennick & Sayle Upholstery` |  |
| `country` | text | Country the supplier makes its goods in. | `United States`, `Vietnam`, `Indonesia` |  |
| `sourcing_region` | text | Domestic (United States), Nearshore (Mexico, trucked across the border) or Overseas (shipped by ocean from Asia and Europe). | `Domestic`, `Overseas`, `Nearshore` |  |
| `specialty` | text | What the supplier mainly makes, for example Upholstery, Case Goods or Rugs. | `Upholstery`, `Case Goods`, `Outdoor Textiles` |  |
| `standard_lead_time_days` | integer | Quoted days from purchase order to arrival at a distribution center. | `42`, `49`, `38` |  |
| `on_time_rate` | decimal | Share of purchase orders that arrived inside the quoted lead time over the last vendor review. | `0.91`, `0.88`, `0.93` |  |
| `quality_score` | decimal | Vendor review score from 1 to 5. | `4.4`, `4.5`, `4.6` |  |
| `vendor_since_year` | integer | Year Corvellan first bought from the supplier. No product of the supplier launched before it. | `2009`, `2010`, `2011` |  |

## dim_category

Merchandise categories rolled up to ten departments.

- **One row is:** Merchandise category
- **Primary key:** `category_id`
- **Rows:** 37

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `category_id` | integer | Category key. Joins to category_id on dim_product. | `1`, `2`, `3` |  |
| `category_name` | text | Merchandise category, for example Sofas, Area Rugs or Floor & Table Lamps. | `Sofas`, `Sectionals`, `Accent Chairs` |  |
| `department_name` | text | Department the category rolls up to; sort by department_sort. | `Living Room`, `Bedroom`, `Dining` |  |
| `department_sort` | integer | Merchandising order of departments for visuals. | `1`, `2`, `3` |  |
| `furniture_flag` | boolean | True for the furniture departments: Living Room, Bedroom, Dining, Home Office and Outdoor. | `true`, `false` |  |
| `default_delivery_class` | text | How most products in the category are delivered: White Glove or Parcel. | `White Glove`, `Parcel` |  |
| `return_propensity_index` | decimal | Merchandising index of how often the category comes back, 1.0 being average. | `1.0`, `0.85`, `1.05` |  |
| `fragility_index` | decimal | Packaging index of how easily the category is damaged in transit, 1.0 being average. | `1.0`, `0.9`, `1.3` |  |

## dim_product

The private-label assortment: furniture, rugs, lighting, decor, bedding and tabletop.

- **One row is:** SKU
- **Primary key:** `product_id`
- **Rows:** 2,383
- **Joins:** `category_id` to [`dim_category`](#dim_category), `supplier_id` to [`dim_supplier`](#dim_supplier)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `product_id` | integer | Product key. Joins to product_id on fact_inventory_monthly, fact_order_line and fact_return. | `1`, `2`, `3` |  |
| `sku` | text | Stock keeping unit code printed on tags and cartons. | `CH-0100001`, `CH-0100002`, `CH-0100003` |  |
| `product_name` | text | Product name with its size, material and color where they apply. | `Calderwyn 3-Seat Sofa, 84 in., Boucle, Smoke`, `Calderwyn 3-Seat Sofa, 92 in., Boucle, Smoke` |  |
| `category_id` | integer | Category key. Joins to dim_category. | `1`, `2`, `3` |  |
| `category_name` | text | Merchandise category of the product. | `Sofas`, `Sectionals`, `Accent Chairs` |  |
| `department_name` | text | Department of the product's category; sort by department_sort. | `Living Room`, `Bedroom`, `Dining` |  |
| `department_sort` | integer | Merchandising order of the product's department, from dim_category. Sort department_name by it. | `1`, `2`, `3` |  |
| `collection_name` | text | Private-label design collection. | `Calderwyn`, `Skarnvald`, `Tidewren` |  |
| `design_style` | text | Design style, for example Modern, Coastal, Mid-Century or Transitional. | `Modern`, `Scandinavian`, `Coastal` |  |
| `primary_material` | text | Main material, for example Walnut, Performance Linen or Wool. | `Boucle`, `Wool Blend`, `Slub Weave` |  |
| `color_name` | text | Color or finish, chosen to suit the material: a stain for wood, a powder coat or plating for metal, a glaze for ceramics, a dye for fabric. Lamps and light fixtures name the finish of their metal hardware. Null for wall art, glassware, mirrors and duvet inserts, for mattresses (see comfort_level) and candles and home fragrance (see scent_name), and where the material already names the finish: Aged Brass, Antiqued Brass, Black Metal, Black Oak, Blackened Oak, Brass, Brushed Brass, Crystal, Matte White Metal, Silver Plate and Whitewashed Pine. | `Smoke`, `Cream`, `Clay` | 14.9% |
| `scent_name` | text | Fragrance of a candle, diffuser or room spray, for example Fig and Cedar. Null for every other product. | `Fir and Clove`, `Fig and Cedar`, `Citrus Grove` | 98.1% |
| `comfort_level` | text | Mattress feel: Plush, Medium, Medium Firm or Firm. Null for every other product. Sort by comfort_level_sort. | `Firm`, `Plush`, `Medium` | 98.3% |
| `comfort_level_sort` | integer | Sort order for comfort_level, softest first: 1 Plush, 2 Medium, 3 Medium Firm, 4 Firm. Null where comfort_level is null. | `4`, `1`, `2` | 98.3% |
| `size_label` | text | Size or configuration. Every rug, bed, mattress, bedding set, sofa, sectional, dining table, desk, media console, mirror and piece of wall art has one. Each style (a collection's item in one material and color) comes in its item's whole size run, for example every bed size for a mattress line, or three to four sizes for a rug; a few long runs leave out the smallest or largest size. Null in categories not sold by size. Sort by size_sort. | `84 in.`, `92 in.`, `100 in.` | 61.3% |
| `size_sort` | integer | Sort order for size_label, by physical size within each kind of size: bed and bedding sizes from Twin to California King (Full/Queen after Full, King/Cal King after King), then sectional configurations by piece count, lengths and diameters in inches, framed pieces by area and rugs by area. Each size_label has one number. Null where size_label is null. | `26`, `29`, `31` | 61.3% |
| `price_tier` | text | Good, Better or Best: the build and finish level of the product's collection, which sets where it sits in each category's price range. A collection is priced as one line, so its sofas, sectionals, beds, dressers and nightstands share the tier, and size and material premiums (leather over fabric, a larger size over a smaller one, a sectional over the same collection's sofa) apply on top. Rugs take their tier mainly from how they are made: hand-knotted rugs are always Best, and machine-made rugs are mostly Good. Every category has products in all three tiers. Tier prices still overlap across items, sizes and materials, so a large Good sofa can cost more than a small Better accent chair. Sort by price_tier_sort. | `Best`, `Good`, `Better` |  |
| `price_tier_sort` | integer | Sort order for price_tier, entry tier first: 1 Good, 2 Better, 3 Best. | `3`, `1`, `2` |  |
| `list_price` | decimal | Regular selling price per unit when the product launched, or when the window opened for a product launched earlier. A product launched after its repricing date shows the price it launched at and never changes. See current_list_price. | `3299.0`, `3549.0`, `3849.0` |  |
| `unit_cost` | decimal | Landed cost per unit (first cost, freight and duty) when the product launched, or when the window opened for a product launched earlier. A product launched after its supplier's cost change in the window's second year shows the cost it launched at. See current_unit_cost. | `1612.28`, `1734.45`, `1881.07` |  |
| `list_margin_pct` | decimal | Gross margin at list_price and unit_cost: the product's margin when the window opened, or at launch for a product launched later. | `0.5113`, `0.5266`, `0.5324` |  |
| `supplier_id` | integer | Supplier that makes the product. Joins to dim_supplier. | `3`, `1`, `21` |  |
| `delivery_class` | text | White Glove (two-person delivery and setup from a distribution center) or Parcel. | `White Glove`, `Parcel` |  |
| `made_to_order_flag` | boolean | True for custom upholstery and other pieces built after the order. Made-to-order items are final sale and always ship white glove. | `false`, `true` |  |
| `service_level_target` | decimal | Chance of not running out during a supplier lead time that the stock planners aim for: 0.95 for parcel items and 0.90 for white glove furniture. Null for made-to-order products, which hold no stock. | `0.9`, `0.95` | 7.1% |
| `weight_class` | text | Standard, Large or Oversized, which drives delivery handling. Sort by weight_class_sort. | `Oversized`, `Large`, `Standard` |  |
| `weight_class_sort` | integer | Sort order for weight_class, lightest first: 1 Standard, 2 Large, 3 Oversized. | `3`, `2`, `1` |  |
| `assembly_required_flag` | boolean | True when the product needs some assembly after delivery. | `false`, `true` |  |
| `launch_date` | date | First day the product could be ordered. | `2020-09-08`, `2011-09-13`, `2024-09-10` |  |
| `discontinued_date` | date | Last day the product could be ordered, when that day fell in the window. Null while the product is still sold, including products in clearance that are retired after the window (see planned_discontinued_date). | `2024-01-16`, `2024-06-28`, `2025-12-16` | 83.7% |
| `current_list_price` | decimal | Regular selling price per unit in force at the end of the window, or on the last day a discontinued product was sold. List prices change only on the four repricing dates of the second year (February 1, May 1, August 1 and October 1), when part of a supplier's cost increase is passed on, most often for goods made in Asia. Merchants usually move first: about seven in ten repricings come before the supplier's cost date (unit_cost_change_date), up to two months ahead, and the rest on it or up to a month after. Order lines from list_price_change_date carry this price. Equals list_price for a product that was not repriced. | `3299.0`, `3549.0`, `3849.0` |  |
| `list_price_change_date` | date | Date the current list price took effect, one of the repricing dates of the window's second year. Order lines on or after it carry current_list_price, earlier lines list_price. Null when the price did not change, including for products launched after their repricing date. | `2025-02-01`, `2025-08-01`, `2025-05-01` | 57.6% |
| `current_unit_cost` | decimal | Landed cost per unit in force at the end of the window, or on the last day a discontinued product was sold. Supplier costs rose during the window's second year, each on its supplier's own date and most for goods made in Asia; order lines from unit_cost_change_date carry this cost. | `1612.28`, `1734.45`, `1881.07` |  |
| `unit_cost_change_date` | date | Date the current unit cost took effect: the supplier's cost change in the window's second year. Order lines on or after it carry current_unit_cost, earlier lines unit_cost. Null when the cost did not change, including for products launched after their supplier's change and for suppliers whose prices held through the window. | `2025-03-03`, `2025-09-01`, `2025-03-10` | 28.3% |
| `planned_discontinued_date` | date | Last day the merchants planned to sell the product once they decided to retire it. It equals discontinued_date for a product retired in the window, and is a date after the window for a product already in clearance at the end of the window. Null for products with no retirement planned. | `2024-01-16`, `2024-06-28`, `2025-12-16` | 83.0% |
| `clearance_start_date` | date | Date the product moved to clearance pricing, ahead of its planned last day: 65 to 124 days ahead for white glove products and 36 to 93 days for parcel products. Every size of one colorway clears on the same day. Markdowns take effect on the Sunday that opens a retail week, and about one in five open on the first day of a semi-annual sale instead, when one falls inside the same range. Some products discontinued early in the window went into clearance before it. Null for products not in clearance by the end of the window, and always null for made-to-order products, which are built after the order and so have no stock to clear: they stop taking orders on their last day at full price. | `2025-09-07`, `2025-01-03`, `2024-02-04` | 84.3% |
| `lifecycle_stage` | text | Stage at the end of the window: Discontinued (last ordered in the window), In Clearance (selling down at clearance prices, to be retired after the window), New in Window (launched in the window) or Core (launched before the window and still in the range). Sort by lifecycle_stage_sort. | `Core`, `Discontinued`, `New in Window` |  |
| `lifecycle_stage_sort` | integer | Sort order for lifecycle_stage, in the order a product moves through them: 1 New in Window, 2 Core, 3 In Clearance, 4 Discontinued. | `2`, `4`, `1` |  |
| `popularity_weight` | decimal | Merchandising demand index used in buying plans. Higher sells more. For an item sold in sizes it carries the size's share of sell-through, so Queen beds and 8 x 10 ft. rugs outsell California King beds and 10 x 14 ft. rugs. | `0.69`, `0.508`, `0.218` |  |

## dim_promotion

The promotional calendar of the two years: sitewide and category sales, app flash sales, Circle member days and a free delivery week each year. Events never overlap. The last row is the next January's Winter Semi-Annual Sale, which opens just after the window: it was already on the calendar when the window closed, so it has no orders, but shoppers hold back for it in late December.

- **One row is:** Promotional event
- **Primary key:** `promotion_id`
- **Rows:** 42

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `promotion_id` | integer | Promotion key, numbered in the order the events start, so it also sorts the events in calendar order. Joins to promotion_id on fact_order and fact_order_line. | `1`, `2`, `3` |  |
| `promotion_code` | text | Short code of the event used in marketing and at checkout. | `WSALE24`, `APP241`, `PRES24` |  |
| `promotion_name` | text | Name of the promotional event, with its year. Sort by promotion_id to list the events in calendar order. | `Winter Semi-Annual Sale 2024`, `App Exclusive: Bedding and Bath Flash Sale 2024` |  |
| `promotion_type` | text | Kind of event, for example Sitewide Percent, Category Percent, App Flash or Loyalty Event. | `Sitewide Percent`, `App Flash`, `Category Percent` |  |
| `start_date` | date | First day of the event. | `2024-01-05`, `2024-02-13`, `2024-02-16` |  |
| `end_date` | date | Last day of the event, inclusive. | `2024-01-21`, `2024-02-14`, `2024-02-19` |  |
| `headline_discount_pct` | decimal | Advertised up-to discount as a fraction, like fact_order_line.discount_pct and the other _pct columns: 0.3 is 30 percent. Sitewide sales of 30 percent give the full rate on Living Room, Bedroom and Dining, 5 points less on Home Office, Outdoor, Rugs and Lighting, and 10 points less on Decor, Bed & Bath and Kitchen & Tabletop. Sitewide sales of 20 and 25 percent give the full rate on the furniture departments (Living Room, Bedroom, Dining, Home Office and Outdoor) and 5 points less elsewhere. Category, loyalty and app events give the full rate on their departments. Free-delivery events carry 0. | `0.3`, `0.15`, `0.2` |  |
| `eligible_departments` | text | Departments the discount applies to, separated by \|. All means every department. | `All`, `Bed & Bath`, `Living Room\|Bedroom\|Dining\|Home Office\|Outdoor` |  |
| `channel_scope` | text | Who can use the event: All Channels, Mobile App (app orders only) or Circle Members (Corvellan Circle members only, in every channel). | `All Channels`, `Mobile App`, `Circle Members` |  |
| `minimum_spend_amount` | decimal | Merchandise spend needed to qualify for the event, in US dollars. Zero when there is no minimum. | `0.0`, `1999.0` |  |
| `planned_traffic_lift` | decimal | Multiplier of normal daily orders that the marketing plan assumed for the event: 1.35 means 35 percent more orders than a normal day. | `1.35`, `1.1`, `1.6` |  |
| `duration_days` | integer | Days the event runs, counting both the start and end dates. | `17`, `2`, `4` |  |

## dim_associate

Store, contact center and trade desk staff, with hire and exit dates. selling_role_flag marks the roles that write orders; store managers, assistant managers and contact center supervisors write none.

- **One row is:** Associate employment
- **Primary key:** `associate_id`
- **Rows:** 912
- **Inactive joins** (a measure switches one on with USERELATIONSHIP): `store_id` to [`dim_store`](#dim_store)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `associate_id` | integer | Associate key. Joins to associate_id on fact_order and fact_order_line. | `1`, `2`, `3` |  |
| `employee_number` | text | HR employee number. | `E40004`, `E40008`, `E40012` |  |
| `associate_name` | text | Fictional first and last name, different for every associate, drawn from common US first names and surnames. Names were checked against a list of well-known people and characters, and against designers and brand names from home furnishings, and those matches redrawn, but with names this common a lesser-known namesake of a real person can remain. | `Heather Garcia`, `Theodore Jones`, `Christy Tran` |  |
| `job_title` | text | Job title, for example Sales Associate, Design Consultant, Store Manager or Contact Center Agent. | `Design Consultant`, `Contact Center Supervisor`, `Sales Associate` |  |
| `store_id` | integer | Store the associate works in. Null for the contact center and the trade desk. Its relationship to dim_store is inactive in the model. Orders reach stores through fact_order.attributed_store_id; use this for staffing views. Switch it on in a measure with USERELATIONSHIP(dim_associate[store_id], dim_store[store_id]). | `1`, `10`, `8` | 11.0% |
| `assignment_code` | text | Store code, CC for the contact center or TRADE for the trade desk. | `CHI-LP`, `CC`, `SHL-NJ` |  |
| `team_name` | text | Store Team, Contact Center or Trade Desk. | `Store Team`, `Contact Center`, `Trade Desk` |  |
| `hire_date` | date | First day worked. A store's opening team is hired two weeks to four months before the store opens. | `2009-10-01`, `2012-03-01`, `2012-10-10` |  |
| `termination_date` | date | Last day worked. Null for associates still employed at the end of the window. | `2025-04-28`, `2024-07-05`, `2024-07-29` | 51.0% |
| `termination_reason` | text | Voluntary, Involuntary or Store Closure. Null for associates still employed at the end of the window. | `Involuntary`, `Voluntary`, `Store Closure` | 51.0% |
| `employment_type` | text | Full-Time or Part-Time. | `Part-Time`, `Full-Time` |  |
| `scheduled_weekly_hours` | integer | Hours the associate is scheduled for in a normal week. | `26`, `45`, `40` |  |
| `commission_rate` | decimal | Share of the written sales an associate takes, after discounts and before any return, paid as commission. Zero for managers and supervisors. | `0.04`, `0.0`, `0.03` |  |
| `selling_role_flag` | boolean | True for roles that write customer orders. | `true`, `false` |  |

## dim_customer

Every retail and trade customer who has ever ordered, back to the first store's opening, whether still buying or lapsed. Most customers who joined years ago have no order in the window.

- **One row is:** Customer
- **Primary key:** `customer_id`
- **Rows:** 776,017
- **Inactive joins** (a measure switches one on with USERELATIONSHIP): `home_store_id` to [`dim_store`](#dim_store), `acquisition_channel_id` to [`dim_channel`](#dim_channel), `home_region_id` to [`dim_region`](#dim_region)

| Column | Type | Description | Examples | Empty |
|---|---|---|---|---:|
| `customer_id` | integer | Customer number, assigned in the order customers joined. Joins to customer_id on fact_delivery, fact_order, fact_order_line and fact_return. | `1`, `2`, `3` |  |
| `customer_type` | text | Retail shopper, or Trade: interior designers, stagers and small hospitality buyers on the trade program, which opened in February 2016. Every trade customer joined after it opened. | `Retail`, `Trade` |  |
| `acquisition_channel_id` | integer | Channel of the customer's first order. A customer who joined before a channel launched joined in a showroom. A customer whose own market had no showroom yet joined online or by phone, unless another showroom was a short drive away. Distance matters too: more than half of the retail customers living under 10 miles from their showroom first bought there, against about one in six of those 50 miles or more away, who mostly first bought online. Its relationship to dim_channel is inactive in the model. Facts reach channels directly; use for acquisition-channel analysis only. Switch it on in a measure with USERELATIONSHIP(dim_customer[acquisition_channel_id], dim_channel[channel_id]). | `1`, `4`, `2` |  |
| `customer_since_date` | date | Date of the customer's first order with Corvellan, on a day its channel was open. The file keeps every customer back to the first showroom's opening in April 2009, lapsed or not, so each join year holds that year's whole intake: small while the chain had few stores and growing as it opened more stores and its website. | `2009-04-18`, `2009-04-19`, `2009-04-20` |  |
| `acquisition_channel` | text | Name of the channel of the customer's first order. | `Showroom`, `Contact Center`, `Website` |  |
| `home_store_id` | integer | Home showroom: the full-price showroom of the customer's own market. A customer who joined while that market had no showroom was homed to the nearest open one, and a showroom that opened before the window took over its market's customers. The column holds one value for the whole window: the showroom serving the market on the window's first day, or on the join day for a later joiner. The only customers homed outside their own market are those of Nashville, Raleigh and Salt Lake City who joined before those showrooms opened during the window (homed to the nearest showroom then open), and those of Shadyside's market who joined after it closed (homed to King of Prussia). Online and phone orders are credited to it until it closes; after a closure they go to the showroom that took over its customers. Nashville, Raleigh and Salt Lake City customers homed elsewhere are credited to their own new showroom from its opening day instead (see fact_order.attributed_store_id). The home showroom is always a full-price store, never an outlet. Customers who live near an outlet, around Aurora, Edison and Ontario, are homed to the nearest full-price showroom (Oak Brook, Short Hills and Irvine), and many of them shop the outlet regularly. So by home store, nearly half of the showroom-channel orders of Oak Brook, Short Hills and Irvine customers are written at an outlet, while those of their customers who live under 10 miles from the showroom are only about 4 to 11 percent outlet orders. To group sales by the store that wrote them, use fact_order.store_id instead. Its relationship to dim_store is inactive in the model. Facts reach stores directly. Switch it on with USERELATIONSHIP to count customers or sum sales by home store. USERELATIONSHIP raises this path's weight, so it beats the fact's own store key; path length does not decide which path wins. | `1`, `2`, `33` |  |
| `home_region_id` | integer | Region of the market the customer lives in, which is the home showroom's region for every customer. Home deliveries ship from the center that serves it. Its relationship to dim_region is inactive in the model. For home-region views use dim_customer.home_region_name, which filters every fact with a customer key (orders, lines, deliveries, returns) with no DAX. Switch this on only for dim_region's own columns; it then beats the facts' store keys. Switch it on in a measure with USERELATIONSHIP(dim_customer[home_region_id], dim_region[region_id]). | `3`, `5`, `4` |  |
| `home_region_name` | text | Name of the region the customer lives in. | `Central`, `West`, `South Central` |  |
| `home_city` | text | City or town the customer lives in, inside the trade area of the showroom of the customer's market. Each city belongs to one market, the one of its nearest full-price showroom, so a city has one home showroom apart from the customers homed elsewhere while their own showroom was not open (see home_store_id). | `Chicago`, `Evanston`, `Skokie` |  |
| `home_state` | text | Two-letter state the customer lives in. A trade area can cross a state line, so it can differ from the home showroom's state. | `IL`, `IN`, `WI` |  |
| `distance_to_showroom_band` | text | Driving distance band from the customer's home city to the home showroom: Under 10 mi, 10 to 25 mi, 25 to 50 mi or 50 mi or more. Sort by distance_band_sort. | `Under 10 mi`, `10 to 25 mi`, `50 mi or more` |  |
| `distance_band_sort` | integer | Sort order for distance_to_showroom_band, nearest first: 1 Under 10 mi, 2 10 to 25 mi, 3 25 to 50 mi, 4 50 mi or more. Sort the band by this column. | `1`, `2`, `4` |  |
| `home_setting` | text | Urban, Suburban or Exurban: the kind of place the customer lives in. | `Urban`, `Suburban`, `Exurban` |  |
| `age_band` | text | Age band of the account holder at the end of the window: 18-24, 25-34, 35-44, 45-54, 55-64 or 65+. It is the age at the first order plus the years since, so customers who joined long ago are older. First-time buyers differ by market: retirement markets are older, young professional metros younger, and buyers under 25 are few and mostly urban. Null for trade accounts, which are businesses. The labels sort in age order as text. | `45-54`, `55-64`, `35-44` | 1.5% |
| `homeowner_status` | text | Homeowner, Recent Mover or Renter at the end of the window: the household's housing at its first order, aged forward like age_band. Recent Mover means the household moved in the 12 months before the end of the window. A move is what sends most households shopping for furniture, so customers who joined in the window's last year are recent movers far more often than long-standing customers. A household that had just moved when it joined years ago has since settled as an owner or a renter, and renters buy homes as the years pass. Ownership rises with age and is lowest in urban cores. Null for trade accounts, which are businesses. | `Homeowner`, `Recent Mover`, `Renter` | 1.5% |
| `circle_member_flag` | boolean | Enrolled in Corvellan Circle, the free loyalty program, by the end of the window. Customers aged 35 to 54 and homeowners join most, the youngest and oldest customers and renters least, and customers who first ordered in the app join far more often than others. Trade accounts earn trade pricing instead and never join. | `true`, `false` |  |
| `circle_enrolled_date` | date | Date the customer joined Corvellan Circle. Null for customers not enrolled by the end of the window. | `2009-04-18`, `2009-07-28`, `2010-04-13` | 48.4% |
| `email_opt_in_flag` | boolean | True when the customer's consent to marketing email is on file at the end of the window. Consent is given at the first order, most often online and least often by phone, more often by customers aged 35 to 54, homeowners and Circle members, and less often by the youngest and oldest customers and renters. Customers who stop buying unsubscribe over the years, so lapsed customers are opted in far less often than new and repeat buyers. Email and Push traffic in fact_order comes only from opted-in customers, who also order more often. | `false`, `true` |  |
| `orders_in_window` | integer | Orders the customer placed in the window. A fixed total for the whole window, so a date filter does not change it; count fact_order rows for orders in a period. | `0`, `1`, `2` |  |
| `first_order_date_in_window` | date | Date of the customer's first order in the window. Null when the customer placed no order in the window. | `2024-04-06`, `2025-02-13`, `2025-06-13` | 60.9% |
| `last_order_date_in_window` | date | Date of the customer's last order in the window. Null when the customer placed no order in the window. | `2024-04-06`, `2025-02-13`, `2025-06-13` | 60.9% |
| `net_sales_in_window` | decimal | Written sales less refunds over the window. A fixed total for the whole window, so a date filter does not change it; sum fact_order for sales in a period. | `0.0`, `1252.97`, `421.93` |  |
| `trailing_12m_net_sales` | decimal | Net sales on orders placed in the window's second year, the basis for the Circle tier. A fixed total, so a date filter does not change it; sum fact_order for sales in a period. | `0.0`, `421.93`, `6713.3` |  |
| `circle_tier` | text | Loyalty tier at the end of the window from net sales in the window's last year: Circle, Circle Plus (from $2,000) or Circle Reserve (from $5,000). Not Enrolled for customers outside Corvellan Circle, which includes every trade customer. Sort by circle_tier_sort. | `Circle`, `Not Enrolled`, `Circle Reserve` |  |
| `circle_tier_sort` | integer | Sort order for circle_tier, from outside the program up to the top tier: 1 Not Enrolled, 2 Circle, 3 Circle Plus, 4 Circle Reserve. | `2`, `1`, `4` |  |
| `customer_lifecycle_segment` | text | Segment from the customer's join date and orders in the window. A customer who joined in the window is New One-Time with one order and New Repeat with two or more. A customer who joined before the window is Lapsed with no order in the window, Returning with one or two and Loyal Returning with three or more. Sort by customer_lifecycle_segment_sort. | `Lapsed`, `Returning`, `Loyal Returning` |  |
| `customer_lifecycle_segment_sort` | integer | Sort order for customer_lifecycle_segment, the customers who joined in the window first, then those on file before it, with Lapsed last: 1 New One-Time, 2 New Repeat, 3 Returning, 4 Loyal Returning, 5 Lapsed. | `5`, `3`, `4` |  |
