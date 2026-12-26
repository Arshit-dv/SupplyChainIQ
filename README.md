# SupplyChainIQ

**End-to-End Supply Chain Analytics, Data Engineering & Data Mining Platform**

SupplyChainIQ is a full-stack analytical platform that transforms raw, multi-dimensional supply chain records (`180,519` order line items, `2015–2018`) into an auditable PostgreSQL star-schema warehouse, a typed REST API, four evaluated data mining pipelines, and an interactive editorial web dashboard.

---

## Key Highlights

- **Auditable Star-Schema Warehouse:** Separates operational provenance (`meta.source_registry`, `meta.etl_runs`, `meta.etl_rejected_rows`) from the analytical mart (`dataco.fact_order_items` + `dim_date`, `dim_product`, `dim_customer`, `dim_geography`) in **Neon Serverless PostgreSQL**.
- **High-Throughput Idempotent ETL:** Streams `180,519` cleaned records in seconds via `psycopg3` **`COPY FROM STDIN`** into staging tables followed by `INSERT ... ON CONFLICT DO NOTHING`, enforcing PII removal, SHA-256 checksum tracking, and explicit rejection logging.
- **Evaluated Data Mining Suite (4 Methods):**
  - **Customer Segmentation (K-Means):** RFM + logistics clustering at `customer_id` grain (`20,652` customers), `StandardScaler`, evaluated across $k=2..7$ (`k=6`, Silhouette `0.3933`).
  - **Market Basket Analysis (FP-Growth):** Multi-item `order_id` basket mining across categories and products with support, confidence, and lift metrics.
  - **Anomaly Detection (Isolation Forest + Tukey IQR):** Unsupervised outlier scoring across sales, profit, discount, quantity, and shipping delay (`1,806` flagged; `1,804` overlap with 2+ IQR flags), surfacing inspectable `order_item_id` evidence rows.
  - **Demand Forecasting (Holt-Winters vs. Baselines):** Strict chronological 6-month holdout split comparing Exponential Smoothing against Seasonal Naive and 3-month Moving Average baselines.
- **Decoupled Compute & Serving:** Heavy ETL and ML training run offline; the FastAPI backend serves compact precomputed JSON artifacts (`~46 KB`) alongside parameterized SQL queries for low-latency, memory-efficient API responses.
- **Interactive Editorial Dashboard:** 6-tab React + TypeScript application (`Overview`, `Order & Logistics`, `Products`, `Data Mining`, `Data Explorer`, `Provenance`) with multi-dimensional filtering, paginated evidence inspection, and live warehouse audit logs.

---

## System Architecture

```mermaid
flowchart LR
    A["Raw CSV\n(DataCo, cp1252)"] --> B["ETL Pipeline\n(Python + Pandas)"]
    B --> C["Neon PostgreSQL\n(meta + dataco schemas)"]
    B --> D["Offline ML Pipelines\n(Scikit-learn, MLxtend, Statsmodels)"]
    D --> E["Precomputed Artifacts\n(phase4_results.json)"]
    C --> F["FastAPI Backend\n(Pydantic + SQLAlchemy)"]
    E --> F
    F --> G["React + TypeScript UI\n(Vite + Recharts + Lucide)"]
```

---

## Tech Stack & Tooling

| Layer | Technologies & Tools |
| --- | --- |
| **Language & Runtime** | Python 3.12, TypeScript 5.6, Node.js 20, SQL |
| **Data Engineering & ETL** | Pandas, NumPy, SQLAlchemy 2, `psycopg` v3 (`COPY FROM STDIN`), SHA-256 verification |
| **Data Warehouse** | Neon Serverless PostgreSQL (isolated `meta` audit & `dataco` star schemas) |
| **Data Mining & ML** | Scikit-learn (`KMeans`, `IsolationForest`, `StandardScaler`, `RobustScaler`), MLxtend (`fpgrowth`, `association_rules`), Statsmodels (`ExponentialSmoothing`) |
| **Backend API** | FastAPI, Pydantic v2, `pydantic-settings`, Uvicorn, CORS Middleware |
| **Frontend & Visualization** | React 18, TypeScript, Vite 5, Recharts 2, `lucide-react`, CSS3 |
| **Testing & Quality** | `pytest` (16 unit, ETL, analytics & API tests), FastAPI `TestClient` (`httpx`), `tsc -b` |
| **CI/CD & Version Control** | Git, GitHub Actions (automated `backend-tests` + `frontend-build` pipelines) |
| **Deployment Targets** | Render (FastAPI web service), Vercel (React SPA), Neon (PostgreSQL) |

---

## Engineering Principles & Guardrails

1. **Zero-Leakage & Honest Baselines:** Classification/forecasting workflows enforce chronological splits and order-time-only features; anomalies are surfaced as statistical outliers for human review rather than labeled as fraud.
2. **Strict Grain Discipline:** Fact tables (`order_item_id` grain), customer clustering (`customer_id` grain), and basket mining (`order_id` grain) never conflate grains or double-count totals.
3. **Privacy & Secrets Hygiene:** All PII (`Customer Fname`, `Lname`, `Email`, `Password`, `Street`, `Zipcode`, `Latitude`, `Longitude`) is stripped during ETL before warehouse load; credentials live strictly in `.env` / host secret managers.
4. **Separate Data Marts:** Datasets remain isolated in dedicated schemas (`dataco`, `meta`) to prevent invalid cross-company joins.

---

## Repository Structure

```text
SupplyChainIQ/
├── .github/workflows/ci.yml      # GitHub Actions: pytest + frontend TypeScript/Vite build
├── analytics/
│   ├── anomaly-detection/        # Method B: Isolation Forest + Tukey IQR outlier evidence
│   ├── association/              # Method D: FP-Growth basket rules (category & product)
│   ├── clustering/               # Method C: Customer RFM + logistics K-Means clustering
│   ├── forecasting/              # Method E: Chronological Holt-Winters vs Seasonal Naive
│   ├── common.py                 # Shared canonical loader reusing the ETL pipeline
│   ├── requirements.txt          # ML/analytics dependencies
│   └── run_phase4_analytics.py   # Offline runner exporting backend JSON artifact
├── backend/
│   ├── app/
│   │   ├── analytics/            # Lightweight precomputed analytics artifact & loader
│   │   ├── api/                  # FastAPI routes (/health, /health/ready, /api/v1/*)
│   │   ├── core/                 # Settings, lazy SQLAlchemy engine, storage client
│   │   ├── schemas/              # Typed Pydantic v2 response contracts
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
│   ├── src/                      # React + TypeScript editorial dashboard (6 tabs)
│   └── package.json
├── tests/                        # Cross-cutting ETL & data mining unit tests
├── .env.example                  # Environment variable template (no secrets)
└── .gitignore
```

---

## Local Development Setup

### 1. Prerequisites
- Python `3.12+`, Node.js `20+`, and a PostgreSQL connection string (e.g., Neon) in `.env` (copied from `.env.example`).

### 2. Backend & ETL Environment
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt -r data-engineering\requirements.txt -r analytics\requirements.txt
```

### 3. Database Migration, ETL & Data Mining (Optional if Neon is already populated)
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
