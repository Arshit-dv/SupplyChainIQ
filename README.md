# SupplyChainIQ

**End-to-End Supply Chain Analytics, Exploratory Data Analysis (EDA) & Data Mining Platform**

SupplyChainIQ is a full-stack analytical platform that transforms raw, multi-dimensional supply chain records (`180,519` order line items across `2015–2018`) into an auditable **PostgreSQL star-schema warehouse**, a typed **FastAPI REST API**, four **evaluated data mining & time-series forecasting pipelines**, and an interactive **React + TypeScript** web application with record-level evidence inspection.

---

## Platform Capabilities

- **Order & Logistics Intelligence (EDA):** Interactive exploratory analysis of order volumes, fulfilment status, scheduled vs. actual shipping duration, shipping-mode performance, and regional delivery variance.
- **Demand & Product Intelligence (EDA):** Historical revenue and unit demand trends, category and department comparisons, discount impact, and profit margin analysis.
- **Pattern Discovery Lab (Evaluated Data Mining):**
  - **Customer Segmentation (K-Means Clustering):** Aggregates line items to the `customer_id` grain (`20,652` unique customers) using **RFM** (Recency, Frequency, Monetary), average discount rate, and late-delivery rate. Features are standardized with **`StandardScaler`** and evaluated across $k = 2..7$ using **Silhouette Score** (`0.3933` at $k = 6$) and inertia, yielding six distinct behavioral cohorts.
  - **Market Basket Analysis (FP-Growth Association Rules):** Encodes multi-item `order_id` baskets into sparse matrices via **`TransactionEncoder`** and mines frequent itemsets and rules with **`fpgrowth`** and **`association_rules`**, reporting **Support**, **Confidence**, **Lift**, and **Leverage** across both category and product hierarchies.
  - **Statistical Anomaly Detection (Isolation Forest + Tukey IQR):** Applies **`RobustScaler`** and **`IsolationForest`** (`1%` contamination) cross-validated against a **Tukey `1.5×IQR`** baseline across sales, discount rate, profit, profit ratio, quantity, and shipping delay—surfacing inspectable `order_item_id` evidence rows and top feature drivers without conflating statistical outliers with fraud.
  - **Time-Series Demand Forecasting (Holt-Winters vs. Baselines):** Enforces a strict **chronological holdout split** (no random shuffling) to benchmark **Holt-Winters Exponential Smoothing** against **Seasonal Naive** ($t - 12$) and **3-Month Moving Average** baselines using **MAE**, **RMSE**, and **MAPE**.
- **Data Explorer & Provenance:** Server-side paginated, searchable, and sortable line-item evidence table paired with a live metadata registry (`SHA-256` file checksums, licensing, known dataset limitations, and ETL run audit logs).

---

## System Architecture

```mermaid
flowchart LR
    A["Public Dataset\n(DataCo CSV, cp1252)"] --> B["Idempotent ETL Pipeline\n(Python, Pandas, psycopg3 COPY)"]
    B --> C["Neon Serverless PostgreSQL\n(meta Audit + dataco Star Schema)"]
    B --> D["Offline ML & Forecasting\n(Scikit-learn, MLxtend, Statsmodels)"]
    D --> E["Precomputed Model Artifacts\n(JSON)"]
    C --> F["FastAPI REST API\n(SQLAlchemy 2, Pydantic v2, Uvicorn)"]
    E --> F
    F --> G["React 18 + TypeScript SPA\n(Vite 5, Recharts 2, Lucide)"]
```

- **Decoupled Compute & Serving:** Heavy data transformations and model training execute offline; the FastAPI service queries the warehouse via parameterized SQL and serves compact precomputed analytics artifacts for low-latency responses.
- **Dual-Schema Isolation:** Operational provenance and rejection logs (`meta` schema) are separated from analytical fact and dimension tables (`dataco` schema) to keep datasets isolated and auditable.

---

## Technology Stack & Engineering Details

### Data Engineering & Warehouse
- **PostgreSQL (Neon Serverless):** Cloud-hosted relational warehouse partitioned into `meta` (`source_registry`, `etl_runs`, `etl_rejected_rows`, `schema_migrations`) and `dataco` (`fact_order_items` at `order_item_id` grain + `dim_date`, `dim_product`, `dim_customer`, `dim_geography`).
- **Python 3.12, Pandas & NumPy:** `cp1252` ingestion, **SHA-256** checksum verification, **PII stripping** (removing names, emails, passwords, street addresses, zip codes, and coordinates), string normalization, duplicate alias removal, and row-level validation with explicit rejection reason codes.
- **SQLAlchemy 2 & `psycopg` v3:** High-throughput bulk loading via PostgreSQL **`COPY FROM STDIN`** into temporary staging tables followed by idempotent **`INSERT ... ON CONFLICT DO NOTHING`** upserts.

### Data Mining & Machine Learning
- **Scikit-learn:** `KMeans`, `IsolationForest`, `StandardScaler`, `RobustScaler`, and `silhouette_score` for customer segmentation and unsupervised anomaly scoring.
- **MLxtend:** `TransactionEncoder`, `fpgrowth`, and `association_rules` for scalable market basket mining at the `order_id` grain.
- **Statsmodels:** `ExponentialSmoothing` (Holt-Winters additive trend and seasonality) for chronological demand forecasting against Seasonal Naive and Moving Average baselines.

### Backend API
- **FastAPI & Uvicorn:** ASGI web server exposing health probes (`/health`, `/health/ready`) and typed analytical endpoints (`/api/v1/filters`, `/overview`, `/trends`, `/logistics`, `/products`, `/orders`, `/provenance`, `/analytics/phase4`).
- **Pydantic v2 & `pydantic-settings`:** Strict request/response schema validation, environment-based configuration, **CORS Middleware**, lazy database engine initialization, and **parameterized SQL** queries to prevent SQL injection.

### Frontend & Visualization
- **React 18 & TypeScript 5.6:** Modular Single-Page Application compiled with **Vite 5** and strict `tsc -b` type checking.
- **Recharts 2, `lucide-react` & CSS3:** Responsive SVG visualizations (`AreaChart`, `BarChart`, `LineChart`), crisp line iconography, tabular monospace numerals, and multi-dimensional cross-filtering across 6 views (`Overview`, `Order & Logistics`, `Products`, `Data Mining`, `Data Explorer`, `Provenance`).

### Testing & CI/CD
- **`pytest`, FastAPI `TestClient` & `httpx`:** Automated unit, ETL transformation/validation, data mining, and mocked API route tests (`16` passing tests).
- **GitHub Actions & Git:** Continuous integration workflow (`.github/workflows/ci.yml`) running automated `pytest` verification (`backend-tests`) and TypeScript/Vite production builds (`frontend-build`) on every push and pull request.

---

## Data Integrity & Analytical Safeguards

1. **Zero-Leakage & Baseline Benchmarking:** Forecasting strictly enforces chronological train/test splits; every model is evaluated against transparent baselines rather than reported in isolation.
2. **Strict Grain Discipline:** Order line items (`order_item_id`), customer profiles (`customer_id`), and basket rules (`order_id`) are aggregated at their exact business grain to prevent double-counting.
3. **Privacy-by-Design & Secrets Hygiene:** Personal identifiers are removed during ETL before warehouse persistence; database credentials and configuration live exclusively in environment variables (`.env`, never committed).
4. **Evidence-First Analytics:** Statistical anomalies and aggregate KPIs link directly to underlying source records rather than making unsupported causal or fraud claims.

---

## Repository Structure

```text
SupplyChainIQ/
├── .github/workflows/ci.yml      # GitHub Actions CI (pytest + TypeScript/Vite build)
├── analytics/
│   ├── anomaly-detection/        # Isolation Forest + Tukey IQR outlier detection
│   ├── association/              # FP-Growth basket rules (category & product levels)
│   ├── clustering/               # Customer RFM + logistics K-Means clustering
│   ├── forecasting/              # Chronological Holt-Winters vs Seasonal Naive
│   ├── common.py                 # Canonical dataset loader reusing the ETL pipeline
│   ├── requirements.txt          # ML & statistical dependencies
│   └── run_phase4_analytics.py   # Offline runner exporting precomputed JSON artifact
├── backend/
│   ├── app/
│   │   ├── analytics/            # Precomputed analytics artifact & cached loader
│   │   ├── api/                  # FastAPI route handlers (/health, /api/v1/*)
│   │   ├── core/                 # Settings, lazy SQLAlchemy engine, storage client
│   │   ├── schemas/              # Pydantic v2 response contracts
│   │   └── services/             # Parameterized SQLAlchemy warehouse query services
│   ├── tests/                    # FastAPI health & API v1 unit tests
│   └── requirements-dev.txt
├── data-engineering/
│   ├── ingestion/                # cp1252 CSV extractor & SHA-256 checksummer
│   ├── transformations/          # PII stripping, normalization & dimension builders
│   ├── validation/               # Raw profiler & row-level rejection validator
│   ├── warehouse/                # Migration runner, remote verifier & COPY loader
│   └── run_dataco_etl.py         # Repeatable ETL CLI (--dry-run supported)
├── database/migrations/
│   └── 001_phase1_foundation.sql # meta + dataco star-schema DDL & source seed
├── docs/
│   ├── architecture/             # Infrastructure & setup documentation
│   ├── data-dictionaries/        # Warehouse schema & dropped-column rationale
│   └── datasets/                 # Candidate dataset review & DataCo audit report
├── frontend/
│   ├── src/                      # React 18 + TypeScript dashboard (6 views)
│   └── package.json
├── tests/                        # Cross-cutting ETL & data mining unit tests
├── .env.example                  # Environment variable template (no secrets)
└── .gitignore
```

---

## Local Development Setup

### 1. Prerequisites
- Python `3.12+`, Node.js `20+`, and a PostgreSQL connection string (e.g., Neon) configured in `.env` (copied from `.env.example`).

### 2. Install Python Dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt -r data-engineering\requirements.txt -r analytics\requirements.txt
```

### 3. Database Migration, ETL & Data Mining
```powershell
.\.venv\Scripts\python.exe data-engineering\warehouse\run_migrations.py
.\.venv\Scripts\python.exe data-engineering\run_dataco_etl.py
.\.venv\Scripts\python.exe analytics\run_phase4_analytics.py
```

### 4. Run API & Frontend Locally
```powershell
# Terminal 1 — FastAPI backend (http://127.0.0.1:8000)
.\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload

# Terminal 2 — React + Vite dashboard (http://127.0.0.1:5173)
cd frontend; npm install; npm run dev
```

### 5. Run Automated Tests & Production Build
```powershell
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m pytest backend\tests tests -v

cd frontend; npm run build
```

---

## Documentation

- **[docs/datasets/dataco-audit.md](docs/datasets/dataco-audit.md)** — DataCo dataset audit (grain, PII, leakage, quality).
- **[docs/data-dictionaries/dataco-dictionary.md](docs/data-dictionaries/dataco-dictionary.md)** — Warehouse table/column dictionary and dropped-column rationale.
- **[docs/architecture/phase1-setup.md](docs/architecture/phase1-setup.md)** — Database connection and migration setup guide.
