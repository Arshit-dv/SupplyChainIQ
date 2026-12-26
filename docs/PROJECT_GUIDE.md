# SupplyChainIQ — Project Guide (Read This to Understand Everything)

> **What this document is:** Your plain-English guide to how **SupplyChainIQ** works, why we make each decision, and what we build step by step. It grows as the project grows.
>
> *(Looking for the technical status & agent handoff log instead? See [HANDOFF.md](HANDOFF.md).)*

---

## 1. The Big Picture (in 60 Seconds)

**SupplyChainIQ** is a **cloud-hosted supply chain analytics and data mining web app** built on a **₹0 budget** (using free-tier cloud services and open-source tools).

Think of it as turning messy raw CSV files into a trustworthy, interactive website where a user can:
1. **Explore** order, shipping, delivery, and product data through charts and filters.
2. **Inspect the actual rows** behind any chart (so you can trust the numbers, not just see a pretty graph).
3. **Discover patterns** using evaluated data mining methods (like clustering, anomaly detection, or predicting late deliveries) — with honest metrics showing how well the model works and what its limits are.
4. **Check where the data came from** (source, licence, columns, missing values, known limits).

**What it is NOT:**
- It is **not** a live ERP system or real-time shipment tracker.
- It does **not** pretend unrelated public datasets belong to one single real company.
- It does **not** invent inventory or stockout numbers from sales-only data.

---

## 2. How Data Flows End to End

```mermaid
flowchart LR
    A["Public Dataset\n(DataCo CSVs)"] --> B["ETL Pipeline\n(Python: Clean & Validate)"]
    B --> C["Analytical Warehouse\n(Neon PostgreSQL)"]
    C --> D["Data Mining / ML\n(Scikit-learn, etc.)"]
    C --> E["Backend API\n(FastAPI)"]
    D --> E
    E --> F["Web App / Dashboard\n(React + TypeScript + Recharts)"]
```

In plain words:
1. **Source:** We start with public, licensed datasets (first: **DataCo Smart Supply Chain**, ~95.9 MB CSV).
2. **Object Storage (Deferred for Release 1):** For Release 1, we skip remote object storage (no Cloudflare R2 or Backblaze B2) and load DataCo directly into Neon PostgreSQL. Remote object storage can be added later when scaling to larger datasets.
3. **ETL (Extract, Transform, Load):** Python scripts read the raw data, check for bad/duplicate/missing values, remove personal info (PII), log every rejected row with a reason, and shape the clean data into tidy tables.
4. **Warehouse (PostgreSQL):** Neon hosts our structured analytical tables — fast to filter, group, and query from an API.
5. **Data Mining / ML:** We train and evaluate models *only* where the data supports them, keeping honest metrics and avoiding "cheating" (target leakage).
6. **Backend API (FastAPI):** A Python web server that safely talks to the database, validates requests, and sends clean JSON data to the frontend. It keeps secrets/passwords off the user's browser.
7. **Frontend (React + TypeScript):** The website users actually see — KPI cards, filters, charts, a data table to inspect underlying rows, and a provenance page.

---

## 3. Why Every Folder Exists

You don't need to memorize all 24 folders — just think of **5 buckets**:

| Bucket | Folder(s) | What lives here |
| --- | --- | --- |
| **Data pipelines** | `data-engineering/` | Python code that loads, cleans, checks, and saves data into the warehouse. |
| **Database design** | `database/migrations/` | SQL/migration scripts that define tables, keys, and indexes in PostgreSQL. |
| **Analysis & ML** | `analytics/` | Notebooks/scripts for exploring data (EDA), clustering, anomalies, classification, etc. |
| **Web app** | `backend/` & `frontend/` | `backend/` = FastAPI server; `frontend/` = React UI. |
| **Docs & safety net** | `docs/`, `tests/`, `.github/` | Guides, dataset audits, automated tests, and CI checks. |
| **Local scratch data** | `data/raw/` *(git-ignored)* | Temporary local copy of downloaded CSVs. **Never committed to Git.** |

---

## 4. The Most Important Rules (and *Why* We Follow Them)

1. **₹0 target budget:** Every cloud tool must have a genuinely usable free tier. No surprise bills or paid upgrades.
2. **Remote-first storage:** The app should work online even when your laptop is turned off. Your laptop is only for writing code and temporary runs.
3. **Separate data marts:** If we later add Olist or M5 data, we keep them in *separate* table groups ("data marts"). Mixing two unrelated companies' data just because both have a `product_id` column produces nonsense insights.
4. **Never silently delete bad rows:** If a row is invalid (e.g., negative quantity or broken date), we record *why* it was rejected so data quality is always transparent.
5. **Define the "grain" first:** Grain simply means *"what does one single row represent?"* For example, in an order-items table, 1 row = 1 line item inside an order (not the whole order). Getting grain wrong causes double-counted totals.
6. **Protect privacy & secrets:**
   - Drop or mask personal info (names, emails, passwords, street addresses) from public datasets before storing them in the warehouse.
   - Database passwords and API keys go in `.env` (local) or the host's secret manager (cloud) — never in Git or React frontend code.
7. **Be honest about what data can prove:** Sales records cannot tell you how much stock is sitting in a warehouse. An unusual shipping cost is an *anomaly*, not automatically *fraud*.

---

## 5. Build Walkthrough (Updated as We Progress)

### Chapter 0 — Foundation & Dataset Placement *(Completed)*
- **What we did:**
  - Read and locked in the 8-page SupplyChainIQ Project Plan & Scope Specification.
  - Created the full repository folder layout matching Section 11 of the plan.
  - Added `.gitignore` (so secrets and big CSVs never get uploaded to GitHub) and `.env.example` (a blank template showing what config values the app will need later).
  - Initialized Git (`git init`) to track our code history safely.
  - Verified official sources and licences for all 5 candidate datasets and picked **DataCo Smart Supply Chain** (CC BY 4.0) as our single starting dataset.
  - Placed `DataCoSupplyChainDataset.csv` (~95.9 MB) and `DescriptionDataCoSupplyChain.csv` (3.4 KB) into `data/raw/dataco/`.
- **Why this matters:** Starting with one well-licensed, cleanly structured repo prevents messy refactors and accidental secret/data leaks later.
- **What comes next:** **Phase 1 — Foundation** (set up database schema design, backend health endpoint, CI checks, and connect free-tier cloud services when you're ready).

### Chapter 1 — Phase 0: Data Audit & Free-Tier Check *(Completed)*
- **What we did:**
  - Wrote a reusable profiling script (`data-engineering/validation/profile_dataco.py`) and inspected all **180,519 rows × 53 columns** of DataCo without altering the raw file.
  - Checked SHA-256 fingerprints, encodings, missing values, duplicates, date range (**Jan 2015 – Jan 2018**), privacy fields, and late-delivery target behavior.
  - Verified the current free-tier limits of **Neon** (PostgreSQL), **Cloudflare R2** (object storage), **Render** (backend), and **Vercel** (frontend).
- **The big discoveries (why auditing first always pays off!):**
  1. **Encoding surprise:** The main CSV uses **`cp1252`** encoding, not standard UTF-8 — reading it normally crashes Python.
  2. **The real grain:** One row = **one order line item** (`Order Item Id` is unique for all 180,519 rows). An order can even contain the *same product twice* (20,756 pairs repeat), so we must never assume `(Order Id, Product Id)` is unique.
  3. **Junk & duplicate columns:** `Product Description` is 100% empty, `Order Zipcode` is 86% empty, `Product Status` never changes, and **6 pairs of columns are exact copies** of each other (e.g., `Sales per customer` = `Order Item Total`). Cleaning these shrinks our database and removes confusion.
  4. **Privacy cleanup:** Names, streets, masked emails/passwords must be dropped before loading into the warehouse. We keep the numeric `Customer Id` and broad geography.
  5. **Sneaky ML trap:** `Late_delivery_risk` marks all **7,754 canceled shipments** as `0` ("not late"). When we later train a model to predict late deliveries, we must remove canceled shipments and never feed post-order columns like `Delivery Status` or `Days for shipping (real)` — otherwise the model would "cheat."
  6. **Free-tier reality check:** DataCo fits *comfortably* inside our ₹0 budget (~130 MB out of 10 GB on R2; ~100 MB out of 1 GB on Neon). Two key gotchas: **Render's free Postgres expires after 30 days** (so we'll use **Neon**), and **Render's free server sleeps after 15 minutes** and only has **512 MB RAM** (so heavy ETL/training runs offline, not inside the API).
- **Full reports:** [dataco-audit.md](datasets/dataco-audit.md) and [free-tier-checklist.md](architecture/free-tier-checklist.md).

### Chapter 2 — Phase 1: Building the Foundation *(Completed)*
- **What we built:**
  1. **Database blueprint (`database/migrations/001_phase1_foundation.sql`):**
     - `meta` schema = the project's **logbook** (`source_registry` stores where each dataset came from, `etl_runs` logs every pipeline run, `etl_rejected_rows` logs any bad row and *why* it was rejected).
     - `dataco` schema = a clean **star schema** with one central fact table (`fact_order_items` — 1 row per order line item) surrounded by 4 helper dimension tables (`dim_date`, `dim_product`, `dim_customer` with **no PII**, `dim_geography`). Keeping DataCo in its own schema means future datasets never collide with it.
  2. **Migration & verification scripts (`data-engineering/warehouse/`):**
     - `verify_remotes.py` tests your Neon PostgreSQL and Cloudflare R2 connections without printing any passwords.
     - `run_migrations.py` applies SQL schema files safely and remembers which ones already ran (so running it twice won't break anything).
  3. **FastAPI backend starter (`backend/app/`):**
     - Reads settings securely from `.env` (`core/config.py`).
     - Connects lazily to PostgreSQL (`core/db.py`) and Cloudflare R2 (`core/storage.py`).
     - Exposes two health endpoints: `/health` (is the server awake?) and `/health/ready` (can the server actually reach the database?).
  4. **Automated tests & CI (`backend/tests/test_health.py`, `.github/workflows/ci.yml`):**
     - Every time code is pushed to GitHub, GitHub automatically runs our backend tests to catch mistakes early.
- **Note on Object Storage:** Cloudflare R2 asked for a credit card, so we skipped it! We're running Release 1 with **Neon PostgreSQL only** for now (DataCo fits comfortably in Neon's 1 GB free tier). When we add bigger datasets later (like M5), we can plug in **Backblaze B2** (10 GB free, no card required for private buckets) without changing our code.
- **Step-by-step setup guide for you:** [phase1-setup.md](architecture/phase1-setup.md).

### Chapter 3 — Phase 2: The DataCo ETL Pipeline *(Completed — Loaded into Neon)*
- **What we built (4 clean stages under `data-engineering/`):**
  1. **Extract (`ingestion/extract_dataco.py`):** Reads the raw CSV using `cp1252` encoding and verifies its SHA-256 fingerprint.
  2. **Transform (`transformations/transform_dataco.py`):** Drops PII (names, emails, passwords, streets, zipcodes, lat/lon), empty/constant columns, and 6 duplicate alias columns; trims trailing spaces; parses dates into `YYYYMMDD` keys.
  3. **Validate (`validation/validate_dataco.py`):** Checks every row for missing required fields, duplicate `order_item_id`, negative/zero quantities, negative prices/discounts, and impossible dates (`shipping < order`). Bad rows are **never silently deleted** — they are tagged with a reason code and logged to `meta.etl_rejected_rows`.
  4. **Load (`warehouse/load_dataco.py`):** Streams clean data into Neon using PostgreSQL **`COPY FROM STDIN`** into temp staging tables, then `INSERT ... ON CONFLICT DO NOTHING`. That means loading 180,519 rows takes **seconds**, and re-running the pipeline creates **zero duplicates**.
- **Bonus catch during Phase 2 prep:** `Category Name = "Electronics"` actually appears under **two different `Category Id`s** (`13` = Footwear, `37` = Outdoors). Keying on `category_id` keeps them separate and accurate!
- **Full data dictionary:** [dataco-dictionary.md](data-dictionaries/dataco-dictionary.md).

### Chapter 4 — Phase 3: The API & Artistic Editorial Dashboard *(Completed)*
- **Backend API (`backend/app/`):**
  - Added typed Pydantic schemas (`schemas/analytics.py`) and parameterized SQLAlchemy queries (`services/dataco_service.py`) so user filters never risk SQL injection.
  - Exposed 7 endpoints under `/api/v1/`: `/filters`, `/overview`, `/trends`, `/logistics`, `/products`, `/orders` (paginated evidence table!), and `/provenance`.
  - All 11 automated tests (`backend/tests/` + `tests/test_dataco_etl.py`) pass.
- **Frontend Web App (`frontend/`):**
  - Built with **React + TypeScript + Vite**, **`lucide-react`** crisp line icons, and **`recharts`** SVG charts.
  - Designed with an **archival editorial print aesthetic** (warm paper `#F6F2EA`, ink `#1F1E1B`, *Fraunces* serif headings + *IBM Plex Sans* body + *IBM Plex Mono* figures, muted slate/terracotta/sage/ochre palette) — **zero emojis**, **no neon glow**.
  - 5 views: **Overview**, **Order & Logistics**, **Products**, **Data Explorer** (searchable/sortable underlying order rows), and **Provenance** (live source registry & ETL audit log).

### Chapter 5 — Phase 4: Initial Data Mining & Evaluation *(Completed)*
- **What we built (4 evaluated methods under `analytics/`):**
  1. **Method C — Customer Clustering (`clustering/customer_clustering.py`):** Grouped `180,519` line items to `20,652` unique customers (`customer_id` grain), standardized RFM + discount + late-delivery features, and evaluated K-Means across $k=2..7$ (selected `k=6`, Silhouette `0.3933`).
  2. **Method D — Market Basket Rules (`association/basket_rules.py`):** Used FP-Growth on multi-item `order_id` baskets (deduplicated per order, with department tags so `Electronics` in Footwear vs Outdoors never collide). Honest finding: top pairs have high support/confidence, but `lift` is around `0.87x–0.90x` (no strong positive cross-sell affinity in this benchmark dataset).
  3. **Method B — Statistical Anomaly Detection (`anomaly-detection/order_anomalies.py`):** Combined Isolation Forest (`1%` contamination → `1,806` rows) with a transparent Tukey `1.5×IQR` baseline (`1,804` overlap with 2+ IQR flags) and surfaced the top `25` `order_item_id` evidence records with their top driving features (never labeling outliers as fraud).
  4. **Method E — Demand Forecasting (`forecasting/demand_forecasting.py`):** Used a strict chronological 6-month holdout split (never shuffled) comparing Holt-Winters Exponential Smoothing (`77.28%` sales MAPE) against Seasonal Naive (`67.29%`) and a 3-month Moving Average. Honest finding: sales hold steady at `~$1.0M–$1.1M/mo` through `2017-10`, then drop sharply in `2017-11..2018-01` as the dataset winds down.
- **Serving & Dashboard:** Exported a compact `45.8 KB` JSON artifact (`backend/app/analytics/phase4_results.json`) served via `/api/v1/analytics/phase4` and visualized in the new **Data Mining** tab — keeping Render's 512 MB RAM safe.

---

## 6. Plain-English Glossary (Growing)

| Term | Plain-English Meaning |
| --- | --- |
| **ETL** | *Extract, Transform, Load* — pull raw data, clean/reshape it, and load it into a clean database. |
| **Data Warehouse** | A database organized specifically for analysis and fast aggregations (sums, averages, trends), not day-to-day app transactions. |
| **Data Mart** | A focused section of a warehouse dedicated to one domain or dataset (e.g., DataCo orders & shipping). |
| **Grain** | What exactly **one row** in a table represents (e.g., "one order line item"). |
| **Provenance** | The history of data: where it came from, its licence, when we got it, and how we changed it. |
| **PII** | *Personally Identifiable Information* — details that can identify a person (name, email, address, password). |
| **Parquet** | A compressed, column-based file format that is much smaller and faster to analyze than CSV. |
| **API** | A bridge that lets the frontend website ask the backend server for specific data (e.g., "give me monthly sales for 2017"). |
| **Target Leakage** | Accidentally feeding a model information that wouldn't actually be known at prediction time (makes a model look unrealistically accurate in testing, then fail in real life). |
| **`.gitignore`** | A list of files/folders Git should ignore so passwords and giant data files never get committed. |
| **`.env` / `.env.example`** | `.env` holds your private local settings/passwords (ignored by Git). `.env.example` is a safe dummy template committed to Git. |
| **Free-tier quota** | The monthly limits (storage, hours, requests) a cloud host gives you for free before charging or pausing the app. |
| **SHA-256 checksum** | A unique digital fingerprint of a file. If even one character changes, the fingerprint changes completely — great for proving raw data wasn't altered. |
| **Encoding (`cp1252` vs `utf-8`)** | The rules a computer uses to turn bytes into text letters. Using the wrong encoding causes errors or garbled characters. |
| **Cold start / Spin-down** | When a free cloud server goes to sleep after being idle to save money. The next visitor waits ~30–60 seconds while it wakes back up. |
| **Egress** | Data leaving a cloud service (e.g., downloading files or sending API responses). Some hosts charge for egress; Cloudflare R2 gives it free. |
| **Star Schema** | A classic warehouse layout with one central **fact table** (numbers/events like orders & sales) linked to smaller **dimension tables** (who, what, where, when). |
| **Migration** | A numbered SQL script that safely builds or updates database tables so your database setup is repeatable and version-controlled. |
| **Idempotent** | Safe to run multiple times without creating duplicates or breaking things (e.g., our migration runner skips files already applied). |
| **Liveness vs Readiness** | `/health` (liveness) asks *"is the API process running?"*; `/health/ready` (readiness) asks *"is the database connected and ready for real requests?"*. |
| **CI (Continuous Integration)** | Automated checks (like running `pytest`) that GitHub runs on every push/PR to catch broken code early. |
| **Virtual environment (`.venv`)** | An isolated box inside your project folder that holds *only* this project's Python packages so they don't mix with your computer's global Python (your code stays outside `.venv/`). |
| **COPY FROM STDIN** | PostgreSQL's bulk-upload fast lane — streams thousands of CSV rows per second instead of sending slow one-by-one `INSERT` commands over the internet. |
| **Dry run (`--dry-run`)** | Running the extract, clean, and validation steps locally to check everything *without* writing anything to the live database. |
| **CORS** | Browser security rule that controls which frontend website URLs are allowed to ask your backend API for data. |
| **Pagination** | Loading big tables a slice at a time (e.g., 25 rows per page) instead of freezing the browser with 180,519 rows at once. |
| **Parameterized query** | Keeping user filter text separate from SQL commands so malicious input can never hijack your database (prevents SQL injection). |
| **Silhouette Score** | A clustering quality score from `-1` to `+1` measuring how similar points are to their own cluster compared to other clusters. |
| **Support / Confidence / Lift** | Basket rule metrics: **Support** = how often items appear together; **Confidence** = how often B appears given A; **Lift** = whether they appear together *more* (`>1`) or *less* (`<1`) than random chance. |
| **Seasonal Naive Baseline** | A simple benchmark forecast that predicts this month will equal the same month last year (`t - 12`), used to test whether a complex model actually adds value. |
