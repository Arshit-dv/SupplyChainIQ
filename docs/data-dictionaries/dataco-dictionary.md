# DataCo Smart Supply Chain — Warehouse Data Dictionary

- **Schema:** `dataco` (isolated from `meta` and future dataset schemas)
- **Source registry ID:** `dataco_smart_supply_chain` ([CC BY 4.0](https://doi.org/10.17632/8gx2fvg2k6))
- **Audit report:** [dataco-audit.md](../datasets/dataco-audit.md)
- **ETL entrypoint:** `data-engineering/run_dataco_etl.py`

---

## 1. `dataco.fact_order_items`
- **Grain:** **1 row = 1 order line item** (`order_item_id` PK)
- **Expected row count:** `180,519` rows (`65,752` unique `order_id`s; `2015-01-01` → `2018-01-31`)

| Column | Type | Key | Description / Source Mapping |
| --- | --- | --- | --- |
| `order_item_id` | `INTEGER` | PK | Unique order line-item identifier (`Order Item Id`) |
| `order_id` | `INTEGER` | IDX | Order header ID (`Order Id`); repeats across items in the same order |
| `order_date_key` | `INTEGER` | FK → `dim_date` | Order date (`YYYYMMDD`) |
| `shipping_date_key` | `INTEGER` | FK → `dim_date` | Actual shipping date (`YYYYMMDD`, nullable) |
| `order_ts` | `TIMESTAMP` | — | Order timestamp (`order date (DateOrders)`) |
| `shipping_ts` | `TIMESTAMP` | — | Shipping timestamp (`shipping date (DateOrders)`) |
| `product_card_id` | `INTEGER` | FK → `dim_product` | Product identifier (`Order Item Cardprod Id`) |
| `customer_id` | `INTEGER` | FK → `dim_customer` | Pseudonymous customer ID (`Customer Id`) |
| `geo_key` | `BIGINT` | FK → `dim_geography` | Surrogate key for order destination |
| `payment_type` | `TEXT` | — | Payment method (`Type`: DEBIT, TRANSFER, PAYMENT, CASH) |
| `shipping_mode` | `TEXT` | IDX | Standard / Second / First Class / Same Day |
| `order_status` | `TEXT` | — | Post-order status (COMPLETE, CANCELED, SUSPECTED_FRAUD, etc.) — **leakage if used for pre-order prediction** |
| `delivery_status` | `TEXT` | IDX | Late delivery / Advance shipping / Shipping on time / Shipping canceled — **post-order leakage** |
| `late_delivery_risk` | `BOOLEAN` | — | `TRUE` iff `Delivery Status == 'Late delivery'`. **Warning:** all 7,754 `Shipping canceled` rows are `FALSE` |
| `days_shipping_real` | `SMALLINT` | — | Actual days to ship — **post-order leakage** |
| `days_shipment_scheduled` | `SMALLINT` | — | Scheduled days to ship (known at order time) |
| `item_quantity` | `SMALLINT` | — | Units ordered (`> 0`) |
| `item_product_price` | `NUMERIC(12,2)` | — | Unit price (`>= 0`) |
| `sales` | `NUMERIC(12,2)` | — | Gross line sales before discount |
| `item_discount` | `NUMERIC(12,2)` | — | Discount amount (`>= 0`) |
| `item_discount_rate` | `NUMERIC(6,4)` | — | Discount fraction (`0.00` – `0.25`) |
| `item_total` | `NUMERIC(12,2)` | — | Net line total after discount (alias of `Sales per customer`) |
| `order_profit` | `NUMERIC(12,2)` | — | Profit per line (`Order Profit Per Order`; can be **negative** — 33,784 rows) |
| `item_profit_ratio` | `NUMERIC(8,4)` | — | Profit ratio (`Order Item Profit Ratio`) |
| `etl_run_id` | `BIGINT` | FK → `meta.etl_runs` | ETL run lineage ID |

---

## 2. Dimension Tables

### `dataco.dim_date` (`date_key` PK, `YYYYMMDD`)
Calendar attributes for every order & shipping date: `full_date`, `year`, `quarter`, `month`, `month_name`, `day`, `day_of_week` (ISO 1=Mon..7=Sun), `day_name`, `is_weekend`.

### `dataco.dim_product` (`product_card_id` PK — 118 products)
`product_name` (trimmed), `category_id` (51 IDs), `category_name` (50 names — **note:** `Electronics` appears under both `Category Id = 13` / `Footwear` and `Category Id = 37` / `Outdoors`!), `department_id` (11), `department_name`, `product_price`, `product_image`.

### `dataco.dim_customer` (`customer_id` PK — 20,652 pseudonymous customers)
`customer_segment`, `customer_city`, `customer_state`, `customer_country`. **Zero PII** (names, emails, passwords, streets, zipcodes, lat/lon dropped in ETL).

### `dataco.dim_geography` (`geo_key` PK — order destination)
Unique combination of `market`, `order_region` (trimmed), `order_country`, `order_state`, `order_city`.

---

## 3. Dropped Raw Columns (and Why)

- **PII / Privacy:** `Customer Fname`, `Customer Lname`, `Customer Email`, `Customer Password`, `Customer Street`, `Customer Zipcode`, `Latitude`, `Longitude`
- **Null / Sparse / Constant:** `Product Description` (100% null), `Order Zipcode` (86.24% null), `Product Status` (constant)
- **Exact Duplicate Aliases (100% identical):** `Sales per customer`, `Benefit per order`, `Product Price`, `Product Card Id`, `Product Category Id`, `Order Customer Id`
