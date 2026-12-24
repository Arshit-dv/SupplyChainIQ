# Free-Tier Infrastructure & Cost Feasibility Checklist

- **Verified date:** 2026-12-21
- **Target operating budget:** **₹0** (no paid plans, no paid APIs, no silent upgrades)
- **Rule:** Re-check official pricing pages right before creating any cloud resource. Do **not** activate paid services without explicit approval.

---

## 1. Selected Candidate Services & Current Free-Tier Limits

| Layer | Candidate | Verified Free-Tier Limits | Key Operational Gotcha | Estimated Release 1 Usage | Fits Free Tier? |
| --- | --- | --- | --- | --- | :---: |
| **Hosted PostgreSQL** | **Neon** (Free) | • **1 GB** storage / project<br>• **100 CU-hours** / month / project<br>• **5 GB** egress / month<br>• Autoscales up to 2 CU | Scales to zero after **5 min** inactivity (brief cold wake-up); hard write stop if >1 GB | ~50–150 MB (180.5k rows normalized + indexes) | **Yes** |
| **Object Storage** | **Backblaze B2** (Free) *(replaces Cloudflare R2 — R2 required a card)* | • **10 GB** permanently free<br>• **No credit card required** (private buckets)<br>• Free egress up to 3× avg monthly storage<br>• Fully **S3-compatible** | Keep bucket private under 10 GB; public buckets or >10 GB require a payment method | ~120 MB (raw 95.9 MB CSV + ~15–25 MB Parquet) | **Yes** |
| **Backend Hosting** | **Render** (Free Web Service) | • **512 MB** RAM, **0.1 CPU**<br>• **750** instance hours / mo<br>• Ephemeral local filesystem | Spins down after **15 min** idle (~1 min cold start); local disk wiped on restart | 1 FastAPI service (~100–250 MB RAM; keep ML inference lightweight) | **Yes** |
| **Frontend Hosting** | **Vercel** (Hobby Free) | • **100 GB** bandwidth / mo<br>• **1M** CDN requests / mo<br>• Hard cap (pauses, no overage) | **Non-commercial / personal use only** under Hobby ToS | Static React SPA (<50 MB traffic in dev/demo) | **Yes** *(non-commercial)* |
| **BI (optional)** | **Power BI Desktop** | Free local desktop authoring | Online sharing/publishing may require paid licence — optional only | Supplementary local `.pbix` | **Yes** |

---

## 2. Important Warnings Found

1. **Render Free PostgreSQL expires after 30 days** — do **not** use Render's free Postgres for persistent data. Use **Neon** (or another non-expiring free Postgres).
2. **Render Free Web Service has only 512 MB RAM** — do **not** load full raw CSVs or heavy model training pipelines inside the FastAPI web server. Run ETL and model training offline/batch, store results/lightweight artifacts remotely, and serve precomputed metrics or small serialized models.
3. **Vercel Hobby forbids commercial use** — fine for this academic/portfolio project. If the project ever becomes commercial, move static hosting to a free commercial-friendly option (e.g., Cloudflare Pages / check current terms).
4. **Neon 1 GB limit** — keep raw CSV archives in **Cloudflare R2**, not PostgreSQL. Load only cleaned analytical warehouse tables, small audit logs, and metadata into Neon.

---

## 3. Storage & Compute Estimate (Release 1 — DataCo Only)

| Asset | Location | Approx. Size |
| --- | --- | ---: |
| Raw `DataCoSupplyChainDataset.csv` + metadata | Cloudflare R2 (`raw/dataco/`) | ~96 MB |
| Processed Parquet files | Cloudflare R2 (`processed/dataco/`) | ~15–25 MB |
| Normalized PostgreSQL warehouse tables + indexes | Neon PostgreSQL | ~60–150 MB |
| Trained lightweight model artifacts + eval JSON | Cloudflare R2 (`artifacts/`) | <10 MB |
| **Total Remote Object Storage** | **Cloudflare R2** | **~130 MB / 10 GB (~1.3%)** |
| **Total Remote Database Storage** | **Neon PostgreSQL** | **~100 MB / 1 GB (~10%)** |

---

## 4. Account Setup Checklist (For Phase 1)

- [ ] GitHub repo created & initial scaffold pushed (confirm remote URL)
- [ ] Neon project created (`DATABASE_URL` saved in local `.env` and Render env vars — **never** committed)
- [ ] Cloudflare R2 bucket created (check billing/card policy before activating; API token scoped to bucket only)
- [ ] Render free web service connected to `backend/` (health check `/health`)
- [ ] Vercel Hobby project connected to `frontend/` (`VITE_API_BASE_URL` pointing to Render URL)
- [ ] Usage check reminders noted for Neon CU-hours/storage and Render 750 hrs/mo
