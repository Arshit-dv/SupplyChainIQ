# Phase 1 Setup Guide — Connect Neon & Cloudflare R2 Locally

Never paste real credentials into chat or commit `.env` to Git. Keep them **only** in your local `.env` (git-ignored) and in Render's secret environment variables.

## 1. Create your local `.env`

Copy `.env.example` to `.env` and fill in your values:

```powershell
Copy-Item .env.example .env
```

Values to fill in:
- **`DATABASE_URL`** → From **Neon** dashboard → *Connection details* → copy the PostgreSQL connection string (`postgresql://...`).
- **`OBJECT_STORAGE_ENDPOINT_URL`** → From **Cloudflare R2** → `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`.
- **`OBJECT_STORAGE_BUCKET`** → Name of the R2 bucket you created (e.g., `supplychainiq-data`).
- **`OBJECT_STORAGE_ACCESS_KEY_ID`** & **`OBJECT_STORAGE_SECRET_ACCESS_KEY`** → From Cloudflare R2 → *Manage R2 API Tokens* (scoped to Read/Write on **only** this bucket).

## 2. Install backend dependencies (recommended in a virtual env)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements-dev.txt
```

## 3. Verify remote connections (Neon + R2)

```powershell
python data-engineering\warehouse\verify_remotes.py
```

Expected output:
```text
[OK] PostgreSQL connected: PostgreSQL ...
[OK] Object storage bucket accessible: supplychainiq-data
All remote services verified!
```

## 4. Apply Phase 1 database schema & source registry migration

```powershell
python data-engineering\warehouse\run_migrations.py
```

This creates:
- `meta.schema_migrations`, `meta.source_registry` (pre-seeded with DataCo metadata), `meta.etl_runs`, `meta.etl_rejected_rows`
- `dataco.dim_date`, `dataco.dim_product`, `dataco.dim_customer` (**no PII**), `dataco.dim_geography`, `dataco.fact_order_items`

Running it a second time safely skips already-applied migrations (`[SKIP]`).

## 5. Run backend tests & start the API locally

```powershell
$env:PYTHONPATH="backend"
pytest backend\tests -v
uvicorn app.main:app --app-dir backend --reload
```

Then open `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/health/ready`.
