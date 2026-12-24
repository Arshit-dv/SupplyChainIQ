# SupplyChainIQ

End-to-End Supply Chain Analytics and Data Mining Platform.

SupplyChainIQ is a cloud-hosted analytical platform built on a **₹0 target operating budget** (verified free-tier infrastructure and open-source tools) for exploring order fulfilment, logistics performance, product demand, and procurement patterns using public and appropriately licensed datasets.

> **Want to understand the whole project in plain English?** Read [docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md) — updated as we build.  
> **Resuming work or picking up this repo?** Read [docs/HANDOFF.md](docs/HANDOFF.md) first for the current phase, decisions, key learnings, open blockers, and next steps.

## Core Principles

- **Separate data marts, honest provenance:** Do not combine unrelated datasets solely on generic column names. Record source, licence, version, grain, coverage, and rejected rows.
- **Zero-cost remote-first architecture:** Persistent raw/processed files live in free-tier remote object storage (e.g., Cloudflare R2); structured analytical tables live in free-tier hosted PostgreSQL (e.g., Neon). No paid upgrades or mandatory paid APIs.
- **Evidence-based analytics:** Every clustering, anomaly detection, classification, association-rule, or forecasting method must document assumptions, baselines, leakage safeguards, metrics, and underlying records.
- **Secrets safety:** Never commit `.env` files or expose database/storage credentials in frontend code.

## Proposed Stack

| Layer | Technologies |
| --- | --- |
| Processing / ETL | Python, Pandas, Polars, DuckDB, SQLAlchemy |
| Warehouse | Hosted PostgreSQL (e.g., Neon) |
| Object Storage | S3-compatible free-tier storage (e.g., Cloudflare R2) |
| Backend API | FastAPI, Pydantic |
| Frontend | React, TypeScript, HTML5, CSS3, Plotly |
| Data Mining / ML | Scikit-learn, MLxtend, Statsmodels |
| BI (supplementary) | Power BI Desktop, DAX, Power Query |
| Testing / CI | Pytest, GitHub Actions |

## Repository Structure

```text
SupplyChainIQ/
├── frontend/               # React + TypeScript web application
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI route handlers
│   │   ├── core/           # Config, logging, DB/storage clients
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # Business logic and query services
│   │   └── analytics/      # API-facing analytics wrappers
│   └── tests/              # Backend API & integration tests
├── data-engineering/
│   ├── ingestion/          # Dataset download/upload & source registry
│   ├── transformations/    # Cleaning & feature/mart transforms
│   ├── validation/         # Schema, integrity & rejection checks
│   └── warehouse/          # Warehouse loaders & audit logging
├── analytics/
│   ├── eda/
│   ├── clustering/
│   ├── anomaly-detection/
│   ├── classification/
│   ├── association/
│   └── forecasting/
├── database/
│   └── migrations/         # Schema migrations
├── docs/
│   ├── HANDOFF.md          # Living progress, decisions & agent handoff log
│   ├── architecture/
│   ├── datasets/
│   ├── data-dictionaries/
│   └── api/
├── tests/                  # Cross-cutting / end-to-end tests
├── .github/workflows/      # CI pipelines
├── .env.example            # Environment variable template (no secrets)
├── .gitignore
└── README.md
```

## Documentation

- [docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md) — Plain-English project guide, data flow diagram, walkthrough & glossary.
- [docs/HANDOFF.md](docs/HANDOFF.md) — Current status, decision log, key learnings, and session log.
- [docs/datasets/candidate-datasets.md](docs/datasets/candidate-datasets.md) — Verified candidate dataset sources & licences.
- [docs/datasets/dataco-audit.md](docs/datasets/dataco-audit.md) — Phase 0 DataCo dataset audit report (schema, grain, PII, leakage, quality).
- [docs/architecture/free-tier-checklist.md](docs/architecture/free-tier-checklist.md) — Verified ₹0 free-tier hosting limits & storage estimates.
- [docs/architecture/phase1-setup.md](docs/architecture/phase1-setup.md) — Step-by-step setup to connect Neon & Cloudflare R2, run migrations, and start the API.
- [docs/data-dictionaries/dataco-dictionary.md](docs/data-dictionaries/dataco-dictionary.md) — Warehouse column dictionary & dropped-column rationale for DataCo.
