# Phase 0 Dataset Audit Report — DataCo Smart Supply Chain

- **Audit date:** 2026-12-21
- **Audit script:** [`data-engineering/validation/profile_dataco.py`](../../data-engineering/validation/profile_dataco.py)
- **Official source:** Mendeley Data — *DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS* ([doi.org/10.17632/8gx2fvg2k6](https://doi.org/10.17632/8gx2fvg2k6))
- **Licence:** **CC BY 4.0** (attribution required; commercial & non-commercial reuse permitted)
- **Approval status:** **APPROVED for Release 1 ETL** (subject to cleaning, PII removal, and leakage rules below)

---

## 1. File Metadata & Integrity Checksums

| File | Size (bytes) | Encoding | SHA-256 |
| --- | ---: | --- | --- |
| `DataCoSupplyChainDataset.csv` | 95,910,149 (~91.5 MiB) | **`cp1252`** *(not UTF-8)* | `fa6d022ed437155e1a2f0378710602848703c8a7f203f7ff5d77805bf8480aa6` |
| `DescriptionDataCoSupplyChain.csv` | 3,444 (~3.4 KiB) | `utf-8` | `9828e34669bd6d77e3b4463364cc44a5d52446b5e246fc258758cfe592566c4b` |

> **Gotcha:** Reading `DataCoSupplyChainDataset.csv` with default UTF-8 fails. Always pass `encoding="cp1252"` in ETL scripts.

---

## 2. Shape, Grain & Keys

- **Rows:** `180,519`
- **Columns:** `53` *(note: `DescriptionDataCoSupplyChain.csv` documents 52 rows)*
- **Exact duplicate rows:** `0`
- **True grain:** **1 row = 1 order line item**
  - `Order Item Id` has **180,519 unique values** (`unique_per_row=True`) → **primary key for `fact_order_items`**.
- **Other entity cardinalities:**
  - `Order Id`: `65,752` unique (~2.75 line items per order)
  - `Product Card Id`: `118` unique
  - `Customer Id`: `20,652` unique
  - `Category Id`: `51` unique *(vs. `Category Name`: **50** unique — check for duplicate name across two IDs in ETL!)*
  - `Department Id`: `11` unique
- **Important key warning:** `(Order Id, Order Item Cardprod Id)` has **20,756 duplicates**. Do **not** assume a product appears only once per order.

---

## 3. Time Coverage & Temporal Sanity

- **Order dates (`order date (DateOrders)`):** `2015-01-01 00:00:00` → `2018-01-31 23:38:00` (`0` unparseable)
- **Shipping dates (`shipping date (DateOrders)`):** `2015-01-03 00:00:00` → `2018-02-06 22:14:00` (`0` unparseable)
- **Rows where `shipping_date < order_date`:** `0`
- Coverage spans **~37 months** (Jan 2015 – Jan 2018).

---

## 4. Missingness & Useless / Constant Columns

| Column | Nulls | % Null | Unique Values | ETL Action |
| --- | ---: | ---: | ---: | --- |
| `Product Description` | 180,519 | **100.00%** | 0 | **Drop** |
| `Order Zipcode` | 155,679 | **86.24%** | 609 | Exclude from core mart (or keep only in staging) |
| `Customer Lname` | 8 | 0.00% | 1,109 | **Drop (PII)** |
| `Customer Zipcode` | 3 | 0.00% | 995 | Drop or note as coarse region only |
| `Customer Email` | 0 | 0.00% | 1 (`XXXXXXXXX`) | **Drop (masked PII / constant)** |
| `Customer Password` | 0 | 0.00% | 1 (`XXXXXXXXX`) | **Drop (masked PII / constant)** |
| `Product Status` | 0 | 0.00% | 1 (constant) | **Drop (constant)** |

All other 46 columns have **0 nulls**.

---

## 5. Redundant Duplicate Column Pairs (100% Identical)

Across all `180,519` rows, these pairs are **100.00% identical** — keep one canonical column per pair in the warehouse:

| Keep (canonical) | Drop (duplicate alias) |
| --- | --- |
| `Order Item Total` | `Sales per customer` |
| `Order Profit Per Order` | `Benefit per order` |
| `Order Item Product Price` | `Product Price` |
| `Order Item Cardprod Id` *(or `Product Card Id`)* | the duplicate copy |
| `Category Id` | `Product Category Id` |
| `Customer Id` | `Order Customer Id` |

---

## 6. Privacy & PII Handling

- **Drop before warehouse load:** `Customer Fname`, `Customer Lname`, `Customer Email`, `Customer Password`, `Customer Street`.
- **Keep:** `Customer Id` (pseudonymous integer identifier), `Customer Segment`, `Customer City`, `Customer State`, `Customer Country`.
- **Note on `Latitude` / `Longitude`:** Treat as approximate customer-area coordinates (do not expose individual-level street locations).

---

## 7. Data Quality Quirks & Anomalies to Handle in ETL

1. **Trailing whitespace in string values:** e.g. `'West of USA '` and `'Smart watch '` → trim all string columns in ETL.
2. **Negative profit values:** `Order Profit Per Order` has **33,784 negative rows** (min `-4,274.98`, median `31.52`, max `911.80`) and `1,177` zeros. These are valid business losses/discounts or anomalies — **do not drop**, flag/analyze them in EDA & anomaly detection.
3. **Zero discount rows:** `10,028` rows have `Order Item Discount = 0` (`Discount Rate = 0`). Valid.
4. **`Category Id` (51) vs `Category Name` (50):** Inspect and document the collision before creating `dim_product` / `dim_category`.
5. **No inventory or procurement ledger:** DataCo contains sales/order/shipping records only. **Never** infer stockouts, inventory levels, or upstream supplier reliability from it.

---

## 8. Target & Leakage Check (`Late_delivery_risk`)

- Class distribution: `1` (late) = **98,977** (54.83%), `0` (not late) = **81,542** (45.17%).
- Exact mapping to `Delivery Status`:
  - `Late delivery`: 98,977 → `Late_delivery_risk = 1`
  - `Advance shipping`: 41,592 → `Late_delivery_risk = 0`
  - `Shipping on time`: 32,196 → `Late_delivery_risk = 0`
  - `Shipping canceled`: **7,754** → `Late_delivery_risk = 0` *(explains the 4,423 mismatches vs `real_days > scheduled_days`)*
- **Modeling rule for Phase 4 classification:**
  - Filter out `Delivery Status == "Shipping canceled"` when training a late-delivery classifier (canceled shipments were never delivered late/on time).
  - **Forbidden leakage features (post-order):** `Delivery Status`, `Days for shipping (real)`, `shipping date (DateOrders)`, `Order Status` (verify availability at prediction time!).
  - **Safe prediction-time features:** `Shipping Mode`, `Days for shipment (scheduled)`, `order date` parts, `Market`, `Order Region`, `Order Country`, `Customer Segment`, `Category Name`, `Department Name`, `Order Item Quantity`, `Order Item Discount Rate`, `Order Item Product Price`, payment `Type`.

---

## 9. Categorical Coverage Summary

- **Markets (5):** LATAM (51,594), Europe (50,252), Pacific Asia (41,260), USCA (25,799), Africa (11,614)
- **Shipping Modes (4):** Standard Class (107,752), Second Class (35,216), First Class (27,814), Same Day (9,737)
- **Payment Types (4):** DEBIT (69,295), TRANSFER (49,883), PAYMENT (41,725), CASH (19,616)
- **Customer Segments (3):** Consumer (93,504), Corporate (54,789), Home Office (32,226)
- **Order Regions:** 23 | **Order Countries:** 164 | **Departments:** 11 | **Categories:** 51 IDs / 50 names

---

## 10. Suitability for Release 1 Modules

| Capability / Method | Supported? | Notes |
| --- | :---: | --- |
| Order & logistics analytics | **Yes** | Strong coverage across modes, markets, regions, dates, delivery status |
| Product & category exploration | **Yes** | 118 products, 11 departments, 51 category IDs |
| Clustering (e.g., regions/customers/products) | **Yes** | Use scaled features + silhouette score |
| Anomaly detection (profit/discount/shipping) | **Yes** | Explain threshold; inspect negative-profit rows without calling them fraud |
| Classification (`Late_delivery_risk`) | **Yes** | Exclude canceled shipments & post-order leakage columns; report F1 & PR-AUC |
| Association rules | **Possible (later)** | 65,752 orders exist, ~2.75 items/order; use `Order Id` basket grain |
| Inventory / stockout prediction | **No** | No inventory ledger in DataCo |
| Supplier / procurement intelligence | **No** | No supplier/PO fields in DataCo |
