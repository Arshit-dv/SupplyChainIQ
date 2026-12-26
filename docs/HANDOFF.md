# SupplyChainIQ — Project Handoff & Living Documentation

> **Purpose:** Single source of truth for any developer or AI agent picking up this project mid-stream. Update this file whenever a task completes, an architectural/scope decision changes, a blocker appears, or a key learning is discovered.

---

## 1. Quick Status Snapshot

- **Last updated:** 2026-12-26
- **Current phase:** **Phase 4 (Initial Data Mining — Methods B, C, D, E built, evaluated, and wired to `/api/v1/analytics/phase4` & Data Mining dashboard tab)**
- **Workspace path:** `c:\Users\Arshit\Desktop\Overlord\SupplyChainIQ`
- **Release 1 target dataset:** DataCo Smart Supply Chain — **APPROVED & LOADED in Neon** (`docs/datasets/dataco-audit.md`)
- **Git initialized:** Yes *(GitHub synced; commits `0ceb020`, `b1170ff`)*
- **Cloud accounts configured:** **Neon PostgreSQL connected, migrated, and loaded** (`001_phase1_foundation.sql` applied; live dashboard verified with filters and charts). Object storage (Cloudflare R2 / Backblaze B2) is **not used** for Release 1. GitHub synced; Render and Vercel accounts exist (not yet deployed).
- **Active blockers:** None
- **Immediate next step:** Preview the new **Data Mining** tab locally against FastAPI, then decide on **Phase 5 (Demand & procurement expansion)** or **Phase 6 (Hardening & deployment to Render + Vercel)**.

---

## 2. Project Guardrails (from Final Project Plan & Scope Specification)

Keep these non-negotiables in mind on every change:

1. **Budget:** ₹0 target operating budget. Free-tier remote services and open-source software only. Do not enable paid upgrades or add mandatory paid APIs/services without explicit user approval. Verify current official pricing/terms before creating resources.
2. **Remote-first persistence:** Raw/processed files live in remote object storage (e.g., Cloudflare R2); structured analytical tables live in hosted PostgreSQL (e.g., Neon). The local machine is for dev/notebooks/temp processing only.
3. **Data integrity:**
   - Do not combine datasets just because they share generic column names.
   - Maintain separate data marts for distinct business processes or unrelated organisations.
   - Record source URL/name, licence/terms, version, retrieval date, checksum (where practical), transformations, and ETL run IDs.
   - Do not silently discard invalid rows — log rejection reasons.
   - Do not infer inventory levels, stockouts, or excess stock from sales-only records.
   - Do not infer supplier performance from marketplace seller identity fields.
   - Remove/avoid unnecessary personal data; use pseudonymous IDs and aggregated geography.
4. **Analytics rigor:**
   - Include a technique only when the dataset supports it.
   - Clustering: proper scaling, silhouette/suitable metrics, cluster interpretation.
   - Anomaly detection: explain algorithm/threshold, show source records, do not label every anomaly as fraud/error.
   - Classification: prevent target leakage, use prediction-time features only, report F1 / PR-AUC.
   - Association rules: valid transaction/basket grain; report support, confidence, lift.
   - Forecasting: time-aware split (never randomly shuffle), baseline comparison, suitable error metrics.
5. **Security:** Secrets only in env vars / provider secret manager. Never commit `.env` or expose DB/storage credentials to frontend code.
6. **Out of scope for Release 1:** ERP integration, real-time tracking, guaranteed cross-company visibility, manufacturing/MES, inventory/reorder automation without an inventory ledger, transactional purchasing/payments, causal claims without defensible method, mandatory paid services.

---

## 3. Roadmap & Progress Tracker

| Phase | Description | Status | Notes |
| --- | --- | --- | --- |
| 0 | Feasibility & data audit | **Done** | DataCo audited (`docs/datasets/dataco-audit.md`), profiling script saved (`data-engineering/validation/profile_dataco.py`), free-tier checklist verified (`docs/architecture/free-tier-checklist.md`) |
| 1 | Foundation (repo, env, remotes, registry, CI) | **Done** | `.venv` set up, FastAPI `/health` & `/health/ready` (3 pytest tests passing), GitHub Actions CI, Neon PostgreSQL connected & `001_phase1_foundation.sql` applied (object storage deferred) |
| 2 | First complete ETL pipeline (DataCo) | **Done** | Modular ETL built, **6/6 pytest passing**, dry-run verified (`180,519 valid / 0 rejected`), Neon loaded & verified, data dictionary documented |
| 3 | Core application & EDA (FastAPI + React) | **Done** | 7 `/api/v1/*` endpoints, **11/11 pytest passing**, editorial/artistic React+TS+Vite dashboard (5 tabs, `lucide-react` icons, zero emojis, no neon), production build passing |
| 4 | Initial data mining (min 2 evaluated methods) | **Done** | **4 evaluated methods** (B: Isolation Forest + IQR, C: K-Means $k=6$ / Silhouette `0.3933`, D: FP-Growth basket rules, E: Holt-Winters vs Seasonal Naive); `16/16` pytest & `npm run build` passing; `Data Mining` tab live |
| 5 | Demand & procurement expansion | Not started | Separate data marts after licence/schema review |
| 6 | Hardening & release | Not started | Error handling, security, tests, free-tier monitoring |
| 7 | Optional extensions | Deferred | Only if justified & feasible |

### Release 1 Acceptance Criteria Checklist

- [ ] Application deployed and accessible online
- [ ] Persistent source/processed/app data stored remotely (independent of dev machine)
- [ ] At least one source-to-warehouse ETL pipeline repeatable, validated, logged, documented
- [ ] Order & logistics analysis + product-level exploration working
- [ ] Filters + aggregate insights + record-level evidence inspection working
- [x] At least two appropriate data mining/predictive techniques implemented & evaluated
- [ ] Dataset provenance, licence/terms, coverage, schema, data quality documented
- [ ] Automated tests cover core transformations and API behaviour
- [ ] No secrets exposed in frontend or committed to version control
- [ ] Stays within ₹0 target operating budget

---

## 4. Repository Structure Status

Created per Section 11 of the specification. Empty leaf directories (e.g., `analytics/` before Phase 4) contain `.gitkeep` so they are preserved in Git.

- `frontend/` — active (React 18 + TypeScript + Vite 5 + Recharts + `lucide-react` editorial dashboard)
- `backend/app/{api,core,schemas,services,analytics}/`, `backend/tests/` — active (`health.py`, `v1.py`, `dataco_service.py`, `phase4_service.py`, `phase4_results.json`, 9 pytest tests)
- `data-engineering/{ingestion,transformations,validation,warehouse}/` — active (DataCo profiler, modular ETL, migration/verification scripts)
- `analytics/{clustering,association,anomaly-detection,forecasting}/` — active (`customer_clustering.py`, `basket_rules.py`, `order_anomalies.py`, `demand_forecasting.py`, `run_phase4_analytics.py`); `analytics/eda/`, `analytics/classification/` — placeholders
- `database/migrations/` — active (`001_phase1_foundation.sql`)
- `docs/` — active (`HANDOFF.md`, `PROJECT_GUIDE.md`, `architecture/`, `datasets/`, `data-dictionaries/`); `docs/api/` — placeholder
- `tests/` — active (`test_dataco_etl.py`, 3 pytest tests); `.github/workflows/` — active (`ci.yml`)
- Root files: `.gitignore`, `.env.example`, `README.md`

---

## 5. Key Decisions & Changes Log

| Date | Decision / Change | Rationale | Impact / Follow-up |
| --- | --- | --- | --- |
| 2026-12-20 | Adopted exact Section 11 repository layout with `.gitkeep` markers | Matches project specification and keeps structure intact in Git | Remove `.gitkeep` from a folder once real files are added |
| 2026-12-20 | Centralized agent handoff & living documentation in `docs/HANDOFF.md` | Single source of truth avoids doc drift when sessions end | Update Sections 1, 3, 5, 6, and 7 after every meaningful milestone |
| 2026-12-20 | Excluded local data files (`*.csv`, `*.parquet`, `*.zip`, `*.duckdb`, `data/`) in `.gitignore` | Enforces remote-first storage and prevents accidental large/restricted dataset commits | Persist approved raw/processed files in remote object storage |
| 2026-12-20 | Selected **DataCo Smart Supply Chain** (CC BY 4.0) as the sole Release 1 dataset; deferred M5, Olist, procurement, and NIST to Phase 5 / prototyping | Simplest clean licence (CC BY 4.0), matches order/fulfilment/shipping/product scope, avoids early complexity | Keep future datasets in separate data marts |
| 2026-12-21 | Created `docs/PROJECT_GUIDE.md` as a separate plain-English learning guide for the user | Keeps `HANDOFF.md` focused on concise technical state for agents while giving the user full conceptual understanding | Update `PROJECT_GUIDE.md` with a new chapter and glossary terms as each phase progresses |
| 2026-12-21 | Approved **DataCo Smart Supply Chain** for Release 1 ETL with mandatory cleaning/privacy rules | Phase 0 audit confirmed 180,519 clean line-item rows (2015–2018), CC BY 4.0 licence, and fits free-tier quotas (~10% of Neon 1 GB, ~1.3% of R2 10 GB) | Drop PII, 100%-null, constant & duplicate alias cols; exclude `Shipping canceled` from late-delivery classification |
| 2026-12-21 | Split warehouse into separate `meta` (provenance/ETL logs) and `dataco` (star schema) PostgreSQL schemas | Keeps datasets isolated (future Phase 5 datasets get their own schema) and enforces auditable ETL tracking | Use `meta.etl_runs` and `meta.etl_rejected_rows` for every pipeline run in Phase 2+ |
| 2026-12-21 | Used lazy SQLAlchemy engine initialization in FastAPI (`backend/app/core/db.py`) | Allows `/health` liveness & unit tests to run cleanly without a live DB or waking Neon from scale-to-zero | `/health/ready` runs `SELECT 1` and returns 503 if DB is unavailable |
| 2026-12-22 | Deferred remote object storage (**Backblaze B2**) until Phase 5 / hardening; proceeding with **Neon PostgreSQL only** for Release 1 | Keeps Release 1 frictionless & strictly ₹0/no-card; DataCo is publicly re-downloadable by DOI and fits comfortably in Neon (~100 MB / 1 GB) | Add Backblaze B2 when scaling to larger datasets (e.g., M5) or archiving raw/Parquet outputs remotely |
| 2026-12-24 | UI/UX design direction: **artistic editorial print aesthetic** (warm paper `#F7F4EE`, ink `#1C1B19`, muted slate/terracotta/sage/ochre accents, serif display + sans + mono tabular numerals, **zero emojis**, `lucide-react` line icons, **no neon glow**) | Explicit user requirement to avoid repetitive glowing-dark AI dashboard clichés | Apply consistently across all Release 1 & Phase 4/5 views |

---

## 6. Key Learnings & Gotchas

- **OS & shell environment:** Development is on **Windows** using **Windows PowerShell 5.1**. Avoid bash syntax (`&&`, `||`, `rm -rf`, `grep`, `head`) in scripts/commands; use PowerShell cmdlets and `;` with `$LASTEXITCODE` checks.
- **Python environment:** Project-local **`.venv`** created at repo root (Python `3.12.4`) with `backend/requirements-dev.txt` **and** `data-engineering/requirements.txt` installed (`fastapi 0.168.4`, `pandas 2.3.3`, `numpy 2.5.5`, `sqlalchemy 2.1.10`, `psycopg 3.3.10`, `boto3 1.45.5`, `pytest 8.4.2`). Always use `.\.venv\Scripts\python.exe`.
- **DataCo encoding trap:** `DataCoSupplyChainDataset.csv` is **`cp1252`**, not UTF-8 (`DescriptionDataCoSupplyChain.csv` is UTF-8). Always read the main CSV with `encoding="cp1252"`.
- **DataCo grain trap:** `Order Item Id` (180,519 unique) is the true PK. `(Order Id, Order Item Cardprod Id)` has **20,756 duplicates** — same product can appear multiple times in one order.
- **DataCo target/leakage trap:** `Late_delivery_risk` matches `Delivery Status == "Late delivery"` 100%, and marks all 7,754 `Shipping canceled` rows as `0`. That causes 4,423 mismatches against `real_days > scheduled_days`. Exclude `Shipping canceled` and all post-order columns when training classifiers.
- **DataCo schema quirks:** 6 redundant 100%-identical column pairs, 100%-null `Product Description`, 86.24%-null `Order Zipcode`, constant `Product Status`, masked `Customer Email`/`Password`, trailing spaces (`'West of USA '`, `'Smart watch '`), and **`Category Name = 'Electronics'` collides across two IDs** (`Category Id = 13` / `Footwear`, `Category Id = 37` / `Outdoors`). Both `Product Card Id` (118) and `Customer Id` (20,652) are 100% consistent with their attribute rows.
- **Free-tier traps:** Render free PostgreSQL expires after 30 days (use **Neon** instead: 1 GB storage, 100 CU-hrs/mo). Render free web service has 512 MB RAM & sleeps after 15 min idle — keep ETL/ML training offline. Vercel Hobby is non-commercial only. Cloudflare R2 requires a credit card for free tier (replaced with Backblaze B2, deferred for Release 1).
- **psycopg3 `%` placeholder trap:** Calling SQLAlchemy's `conn.exec_driver_sql(sql_content)` passes an empty parameter tuple, causing `psycopg` v3 to crash on literal `%` chars in SQL comments (e.g. `100%-null`). Fixed in `run_migrations.py` by calling `conn.connection.driver_connection.execute(sql_content)` directly with no params.
- **Specification source:** The 8-page project plan PDF (`SupplyChainIQ — Final Project Plan & Scope Specification`) was provided directly in the initial session. Keep its core constraints reflected here because the PDF file itself is not currently stored inside the repo.

---

## 7. Session Activity Log

### 2026-12-20 — Session 1 (Project Onboarding & Scaffold)
- Reviewed the full 8-page **SupplyChainIQ Final Project Plan & Scope Specification**.
- Confirmed workspace `c:\Users\Arshit\Desktop\Overlord\SupplyChainIQ` was empty.
- Created the full Section 11 directory tree (24 directories with `.gitkeep` placeholders).
- Created `.gitignore`, `.env.example`, `README.md`, and this living handoff document `docs/HANDOFF.md`.
- **Left unfinished / next up:** Git init check, Phase 0 dataset audit (`docs/datasets/`), and free-tier hosting verification checklist (`docs/architecture/`).

### 2026-12-20 — Session 1 (continued: Git init & Dataset Sources)
- User initialized Git (`git init`).
- Verified official sources and licences for all 5 candidate datasets (DataCo, M5, Olist, USAspending/OCDS, NIST sample) via web search.
- Created `docs/datasets/candidate-datasets.md` with sources, licences, roles, limitations, and download guidance.
- Created `data/raw/dataco/` directory for local dataset storage.

### 2026-12-21 — Session 2 (Project Learning Guide & Phase 0 Audit)
- Confirmed both DataCo CSVs are in `data/raw/dataco/` (`DataCoSupplyChainDataset.csv` 95.9 MB, `DescriptionDataCoSupplyChain.csv` 3.4 KB).
- Created `docs/PROJECT_GUIDE.md` (plain-English guide) and linked it from `README.md`.
- Created and ran `data-engineering/validation/profile_dataco.py` (Python 3.12.4 + pandas 2.2.2) — profiled checksums, encoding, grain, nulls, duplicates, date ranges, categorical distributions, target/leakage, numeric sanity, and PII columns.
- Verified current free-tier limits for Neon, Cloudflare R2, Render, and Vercel via web search.
- Completed Phase 0 deliverables: `docs/datasets/dataco-audit.md`, `docs/architecture/free-tier-checklist.md`, updated `docs/datasets/candidate-datasets.md`.
- **Left unfinished / next up:** Phase 1 (Foundation) — confirm cloud accounts (or start locally with PostgreSQL schema DDL + FastAPI `/health` + CI workflow).

### 2026-12-21 — Session 2 (continued: Phase 1 Foundation Code)
- User confirmed accounts exist on GitHub, Neon, Cloudflare R2, Render, and Vercel.
- Built FastAPI backend foundation (`backend/app/main.py`, `core/{config,db,storage}.py`, `api/health.py`, `requirements*.txt`).
- Created `database/migrations/001_phase1_foundation.sql` (`meta` provenance/ETL schemas + `dataco` star schema with zero PII and DataCo seeded in `meta.source_registry`).
- Created `data-engineering/warehouse/run_migrations.py` and `verify_remotes.py`.
- Added `backend/tests/test_health.py` and `.github/workflows/ci.yml`.
- Created `docs/architecture/phase1-setup.md` and verified Python syntax (`py_compile` passed on all 8 `.py` files).
- Created project-local `.venv` at repo root, installed `backend/requirements-dev.txt`, and ran `pytest backend\tests -v` → **3 passed in 1.42s**.
- **Left unfinished / next up:** User populates `.env`, runs `.\.venv\Scripts\python.exe data-engineering\warehouse\verify_remotes.py` & `run_migrations.py`; then start **Phase 2 (DataCo ETL pipeline)**.

### 2026-12-22 — Session 3 (Phase 1 Completed — Neon Connected & Migrated)
- Skipped Cloudflare R2 (required credit card / billing authorization); updated `free-tier-checklist.md` to Backblaze B2 and deferred object storage for Release 1 (Neon PostgreSQL only).
- Fixed `psycopg` v3 `%` placeholder bug in `data-engineering/warehouse/run_migrations.py` (`raw_conn.execute(sql_content)`).
- User configured Neon `DATABASE_URL` in local `.env` (never read by agent) and ran `run_migrations.py` → **`[OK] 001_phase1_foundation.sql`**.
- **Left unfinished / next up:** **Phase 2 — Build & run the repeatable DataCo ETL pipeline** (also install `pandas` in `.venv` via `data-engineering/requirements.txt`).

### 2026-12-22 — Session 3 (continued: Phase 2 DataCo ETL Built & Dry-Run Verified)
- Verified `Category Name = 'Electronics'` collision (`13`=Footwear, `37`=Outdoors) and confirmed `Product Card Id` (118) and `Customer Id` (20,652) have 1:1 attribute consistency.
- Created `data-engineering/requirements.txt` and installed `pandas 2.3.3` + `numpy 2.5.5` into `.venv`.
- Built modular ETL: `ingestion/extract_dataco.py`, `transformations/transform_dataco.py`, `validation/validate_dataco.py`, `warehouse/load_dataco.py` (fast `COPY FROM STDIN` + `ON CONFLICT DO NOTHING` + `meta.etl_runs` / `meta.etl_rejected_rows`), and `run_dataco_etl.py` (`--dry-run` supported).
- Added `tests/test_dataco_etl.py`, updated `.github/workflows/ci.yml` to run both backend and ETL tests, wrote `docs/data-dictionaries/dataco-dictionary.md`, updated `PROJECT_GUIDE.md` (*Chapter 3*).
- Verified: **6/6 pytest passed** and `--dry-run` processed **180,519 valid / 0 rejected** (`dim_date=1,133`, `dim_product=118`, `dim_customer=20,652`, `dim_geography=3,772`).
### 2026-12-24 — Session 4 (Phase 3 Core API & Artistic Editorial Frontend)
- Locked UI direction: archival editorial print look (`#F6F2EA` paper, `#1F1E1B` ink, *Fraunces* / *IBM Plex Sans* / *IBM Plex Mono*, muted mineral palette, `lucide-react` line icons, **zero emojis**, **no neon glow**).
- Built FastAPI v1 layer: `backend/app/schemas/analytics.py`, `backend/app/services/dataco_service.py` (parameterized SQLAlchemy queries), `backend/app/api/v1.py` (`/filters`, `/overview`, `/trends`, `/logistics`, `/products`, `/orders`, `/provenance`), wired into `main.py`.
- Added `backend/tests/test_api_v1.py` → **11/11 pytest passed in 2.40s**.
- Scaffolded `frontend/` (React 18, TypeScript, Vite 5, Recharts 2, `lucide-react`), built 5 editorial tabs (`Overview`, `Order & Logistics`, `Products`, `Data Explorer`, `Provenance`).
- Fixed Windows/npm `tsconfig.json` implicit `@types` error by setting `"types": ["vite/client"]` and verified `tsc -b && vite build`.
- **Left unfinished / next up:** User previews live app locally against Neon, then start **Phase 4 (Initial Data Mining)** & update CI to include `npm run build`.

### 2026-12-26 — Session 5 (Pre-Phase 4 Audit & CI/Doc Sync)
- Confirmed GitHub sync (`0ceb020`, `b1170ff`), live Neon warehouse data, and local React dashboard with working filters and charts (no Cloudflare R2 or Backblaze B2 used for Release 1).
- Verified `pytest backend/tests tests -v` (11/11 passing) and `frontend` production build (`tsc -b && vite build`).
- Updated `.github/workflows/ci.yml` to add `frontend-build` (`npm ci` + `npm run build`) and synced `HANDOFF.md`, `PROJECT_GUIDE.md`, and `README.md`.
- **Next up:** **Phase 4 (Initial Data Mining — minimum 2 evaluated methods)**.

### 2026-12-26 — Session 5 (continued: Phase 4 Data Mining Implemented & Evaluated)
- Added `analytics/requirements.txt` (`scikit-learn`, `mlxtend`, `statsmodels`) and shared loader `analytics/common.py` reusing the Phase 2 ETL pipeline (`180,519` rows).
- Implemented and evaluated 4 methods:
  - **Method C (`analytics/clustering/customer_clustering.py`):** RFM + logistics K-Means at `customer_id` grain (`20,652` customers); selected `k=6` with `Silhouette=0.3933`.
  - **Method D (`analytics/association/basket_rules.py`):** FP-Growth at `order_id` multi-item basket grain (`15` category rules, `15` product rules; disambiguated `Electronics` by department; documented honest `lift <= 1.0x`).
  - **Method B (`analytics/anomaly-detection/order_anomalies.py`):** Isolation Forest (`1,806` flagged / `1.0%`) + Tukey IQR baseline (`1,804` overlap with 2+ IQR flags) with top `25` inspectable `order_item_id` evidence rows (never labeled as fraud).
  - **Method E (`analytics/forecasting/demand_forecasting.py`):** Chronological holdout (`6` months) comparing Holt-Winters (`77.28%` MAPE) vs Seasonal Naive (`67.29%` MAPE) — documented `2017-11..2018-01` dataset wind-down.
- Exported lightweight `backend/app/analytics/phase4_results.json` (`45.8 KB`), added `/api/v1/analytics/phase4`, built the **Data Mining** tab in `frontend/src/App.tsx`, and updated `.github/workflows/ci.yml` to install `analytics/requirements.txt`.
- **Verified:** `16/16` pytest passing (`backend/tests` + `tests/test_dataco_etl.py` + `tests/test_phase4_analytics.py`) and `frontend` `npm run build` passing.

---

## 8. How to Resume (Checklist for the Next Agent)

1. Read `docs/HANDOFF.md` (this file) and `README.md`.
2. Inspect the current workspace and `git status` (if Git is initialized) to verify what changed since the last log entry.
3. Confirm with the user whether any dataset files or free-tier cloud accounts (Neon, Cloudflare R2, GitHub, Render, Vercel) are now ready.
4. Proceed from the **Immediate next step** in Section 1.
5. Before finishing your turn or session on any milestone, update `docs/HANDOFF.md` (Sections 1, 3, 5, 6, and 7) so the next agent has accurate state.
