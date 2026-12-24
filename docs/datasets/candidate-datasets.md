# Candidate Datasets — SupplyChainIQ

> **Status:** Phase 0 (Preliminary source & licence review completed; actual file schema/grain/quality inspection pending download).  
> **Rule:** Keep datasets in **separate data marts** unless shared identifiers, grain, time period, and business meaning genuinely match. Do **not** infer inventory/stockouts from sales-only data or supplier performance from marketplace seller IDs.

---

## 1. Release 1 Primary Dataset (Recommended First)

### DataCo Smart Supply Chain
- **Role:** Initial end-to-end ETL pipeline for order, product, fulfilment, and shipping analysis (plus Release 1 EDA and initial data mining).
- **Official source:** Mendeley Data — *DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS*  
  DOI: https://doi.org/10.17632/8gx2fvg2k6
- **Creators:** Fabian Constante, Fernando Silva, António Pereira.
- **Licence:** **CC BY 4.0** (free to share, adapt, and build upon with attribution).
- **Expected files:**
  - `DataCoSupplyChainDataset.csv` (structured transaction, shipping, customer, product data)
  - `DescriptionDataCoSupplyChain.csv` (column descriptions / metadata)
  - `tokenized_access_logs.csv` (clickstream logs — optional, defer for Release 1)
- **Key limitations & checks before ETL:**
  - Does **not** provide a complete inventory movement or procurement ledger.
  - Check for personal/customer fields (email/password/names/streets) and drop or pseudonymize before loading to the warehouse.
  - Verify encoding, row count, duplicates, date ranges, and exact delivery-delay target leakage columns before modeling.

---

## 2. Phase 5 Expansion Candidates (Separate Data Marts)

### M5 Forecasting (Walmart)
- **Role:** Demand forecasting and product/time-series analysis (hierarchical daily unit sales, calendar, sell prices).
- **Official source:** Kaggle — *M5 Forecasting - Accuracy* competition (University of Nicosia / Walmart).
- **Licence / terms:** Competition, **academic, and non-commercial use** (review Kaggle competition rules page before any redistribution or hosted public deployment).
- **Key limitations & checks:**
  - Sales observations do **not** establish on-hand inventory or stockouts (zero sales ≠ out of stock).
  - Large wide daily files — process in Parquet/DuckDB/Polars batches rather than loading wholesale into free-tier PostgreSQL.

### Olist Brazilian E-Commerce
- **Role:** Relational order, seller, product, payment, review, and delivery analysis (good for multi-table warehouse modelling and association rules if basket grain supports it).
- **Official source:** Kaggle — *Brazilian E-Commerce Public Dataset by Olist* (~100k orders, 2016–2018, multiple relational CSVs).
- **Licence:** **CC BY-NC-SA 4.0** (Attribution, **Non-Commercial**, **ShareAlike**).
- **Key limitations & checks:**
  - ShareAlike + Non-Commercial terms apply to remixes/redistributions — document attribution clearly and verify suitability before hosting publicly.
  - Seller records describe marketplace sellers, **not** upstream manufacturers or supplier reliability.

### Public Procurement / Contract Award Data (e.g., USAspending or OCDS)
- **Role:** Procurement spend, award trends, supplier concentration, and buyer–supplier relationships.
- **Official sources (pick one clean subset):**
  - **USAspending** (U.S. federal contract awards): https://api.usaspending.gov/ (Public Domain / CC0; REST & bulk download APIs).
  - **Open Contracting Data Standard (OCDS)** publishers (e.g., UK *Find a Tender* under Open Government Licence): https://www.open-contracting.org/
- **Licence:** Public Domain / CC0 (USAspending) or publisher-specific Open Government Licence (OCDS — verify per publisher).
- **Key limitations & checks:**
  - Contract awards are **not** internal purchase orders or goods-receipt records.
  - Filter to a bounded time window/agency so data fits free-tier storage comfortably.

### NIST Sample Purchasing / Supply Chain Data
- **Role:** Lightweight schema/sample dataset for supplier–product–project relationship exploration and prototyping.
- **Official source:** NIST Public Data Repository — `Sample_Data_Sets.zip` (~20.4 KB)  
  DOI: https://doi.org/10.18434/M32183  
  Landing page: https://data.nist.gov/od/id/mds2-2183
- **Licence:** Verify exact terms on the NIST landing page before redistribution.
- **Key limitations & checks:**
  - Very small sample (~20 KB); suitable for schema inspection, unit tests, or demos — **not** for large-scale analytics or forecasting. Clearly label if used for demos.

---

## 3. Recommended Download & Storage Workflow

1. **Start with DataCo only** for Release 1 (don't download everything at once).
2. Download locally into a git-ignored folder (e.g., `data/raw/dataco/`) — `.gitignore` already excludes `data/`, `*.csv`, `*.zip`, and `*.parquet`.
3. Record exact retrieval date, source URL, version, and SHA-256 checksum in a dataset audit note under `docs/datasets/`.
4. Once remote object storage (e.g., Cloudflare R2) is configured, upload raw immutable copies there and keep local copies temporary.

---

## 4. Verification Status Checklist

| Dataset | Source Verified | Licence Verified | File Inspected | Approved for ETL |
| --- | :---: | :---: | :---: | :---: |
| DataCo Smart Supply Chain | Yes (Mendeley DOI) | Yes (CC BY 4.0) | Yes (`dataco-audit.md`) | **Yes (Release 1)** |
| M5 Forecasting | Yes (Kaggle) | Partial (check redistribution terms) | Pending | Pending |
| Olist Brazilian E-Commerce | Yes (Kaggle) | Yes (CC BY-NC-SA 4.0) | Pending | Pending |
| USAspending / OCDS | Yes | Yes (CC0 / OGL per publisher) | Pending | Pending |
| NIST Sample Purchasing | Yes (NIST DOI) | Pending landing page check | Pending | Pending |
