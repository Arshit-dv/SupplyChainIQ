-- SupplyChainIQ — Migration 001: Phase 1 Foundation
-- Creates:
--   1. `meta` schema   : schema migration tracking, source registry, ETL run & rejection logs
--   2. `dataco` schema : isolated Release 1 star schema for DataCo Smart Supply Chain
--
-- Design rules (from Phase 0 audit):
--   * Separate schema per dataset/domain (do NOT mix unrelated datasets).
--   * True fact grain: 1 row = 1 order line item (`order_item_id` PK).
--   * Zero PII stored (Customer Fname/Lname/Email/Password/Street dropped in ETL).
--   * Drop redundant 100%-duplicate alias cols, 100%-null `Product Description`,
--     and constant `Product Status`.

CREATE SCHEMA IF NOT EXISTS meta;
CREATE SCHEMA IF NOT EXISTS dataco;

-- ---------------------------------------------------------------------------
-- 1. Provenance & ETL Audit Tables (`meta` schema)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS meta.schema_migrations (
    migration_name TEXT PRIMARY KEY,
    applied_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS meta.source_registry (
    source_id       TEXT PRIMARY KEY,
    display_name    TEXT NOT NULL,
    source_url      TEXT NOT NULL,
    licence         TEXT NOT NULL,
    version_label   TEXT,
    retrieval_date  DATE,
    file_name       TEXT,
    file_size_bytes BIGINT,
    sha256_checksum TEXT,
    encoding        TEXT,
    grain_note      TEXT NOT NULL,
    known_limits    TEXT,
    approved        BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS meta.etl_runs (
    run_id          BIGSERIAL PRIMARY KEY,
    source_id       TEXT NOT NULL REFERENCES meta.source_registry (source_id),
    pipeline_name   TEXT NOT NULL,
    status          TEXT NOT NULL CHECK (status IN ('running', 'succeeded', 'failed')),
    started_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at     TIMESTAMPTZ,
    rows_read       INTEGER NOT NULL DEFAULT 0,
    rows_loaded     INTEGER NOT NULL DEFAULT 0,
    rows_rejected   INTEGER NOT NULL DEFAULT 0,
    raw_object_key  TEXT,
    error_message   TEXT
);

CREATE TABLE IF NOT EXISTS meta.etl_rejected_rows (
    rejection_id    BIGSERIAL PRIMARY KEY,
    run_id          BIGINT NOT NULL REFERENCES meta.etl_runs (run_id) ON DELETE CASCADE,
    source_row_num  INTEGER,
    natural_key     TEXT,
    reason_code     TEXT NOT NULL,
    reason_detail   TEXT,
    logged_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Seed DataCo source registry entry (from Phase 0 audit)
INSERT INTO meta.source_registry (
    source_id,
    display_name,
    source_url,
    licence,
    version_label,
    retrieval_date,
    file_name,
    file_size_bytes,
    sha256_checksum,
    encoding,
    grain_note,
    known_limits,
    approved
) VALUES (
    'dataco_smart_supply_chain',
    'DataCo Smart Supply Chain',
    'https://doi.org/10.17632/8gx2fvg2k6',
    'CC BY 4.0',
    'Mendeley Data v5 / CSV',
    '2026-12-20',
    'DataCoSupplyChainDataset.csv',
    95910149,
    'fa6d022ed437155e1a2f0378710602848703c8a7f203f7ff5d77805bf8480aa6',
    'cp1252',
    '1 row = 1 order line item (PK: Order Item Id, 180,519 rows; 65,752 unique orders).',
    'No inventory or procurement ledger. PII dropped before load. 7,754 Shipping canceled rows carry Late_delivery_risk=0 and must be excluded from late-delivery classification.',
    TRUE
)
ON CONFLICT (source_id) DO NOTHING;

-- ---------------------------------------------------------------------------
-- 2. DataCo Star Schema (`dataco` schema)
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS dataco.dim_date (
    date_key    INTEGER PRIMARY KEY,         -- YYYYMMDD
    full_date   DATE NOT NULL UNIQUE,
    year        SMALLINT NOT NULL,
    quarter     SMALLINT NOT NULL,
    month       SMALLINT NOT NULL,
    month_name  TEXT NOT NULL,
    day         SMALLINT NOT NULL,
    day_of_week SMALLINT NOT NULL,           -- 1=Mon .. 7=Sun (ISO)
    day_name    TEXT NOT NULL,
    is_weekend  BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS dataco.dim_product (
    product_card_id  INTEGER PRIMARY KEY,
    product_name     TEXT NOT NULL,
    category_id      INTEGER NOT NULL,
    category_name    TEXT NOT NULL,
    department_id    INTEGER NOT NULL,
    department_name  TEXT NOT NULL,
    product_price    NUMERIC(12, 2) NOT NULL CHECK (product_price >= 0),
    product_image    TEXT
);

-- Pseudonymous customer dimension (NO names, emails, passwords, or street addresses)
CREATE TABLE IF NOT EXISTS dataco.dim_customer (
    customer_id      INTEGER PRIMARY KEY,
    customer_segment TEXT NOT NULL,
    customer_city    TEXT NOT NULL,
    customer_state   TEXT NOT NULL,
    customer_country TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dataco.dim_geography (
    geo_key       BIGSERIAL PRIMARY KEY,
    market        TEXT NOT NULL,
    order_region  TEXT NOT NULL,
    order_country TEXT NOT NULL,
    order_state   TEXT NOT NULL,
    order_city    TEXT NOT NULL,
    CONSTRAINT uq_dataco_geo UNIQUE (market, order_region, order_country, order_state, order_city)
);

CREATE TABLE IF NOT EXISTS dataco.fact_order_items (
    order_item_id            INTEGER PRIMARY KEY,
    order_id                 INTEGER NOT NULL,
    order_date_key           INTEGER NOT NULL REFERENCES dataco.dim_date (date_key),
    shipping_date_key        INTEGER REFERENCES dataco.dim_date (date_key),
    order_ts                 TIMESTAMP NOT NULL,
    shipping_ts              TIMESTAMP,
    product_card_id          INTEGER NOT NULL REFERENCES dataco.dim_product (product_card_id),
    customer_id              INTEGER NOT NULL REFERENCES dataco.dim_customer (customer_id),
    geo_key                  BIGINT NOT NULL REFERENCES dataco.dim_geography (geo_key),
    payment_type             TEXT NOT NULL,
    shipping_mode            TEXT NOT NULL,
    order_status             TEXT NOT NULL,
    delivery_status          TEXT NOT NULL,
    late_delivery_risk       BOOLEAN NOT NULL,
    days_shipping_real       SMALLINT NOT NULL,
    days_shipment_scheduled  SMALLINT NOT NULL,
    item_quantity            SMALLINT NOT NULL CHECK (item_quantity > 0),
    item_product_price       NUMERIC(12, 2) NOT NULL CHECK (item_product_price >= 0),
    sales                    NUMERIC(12, 2) NOT NULL,
    item_discount            NUMERIC(12, 2) NOT NULL CHECK (item_discount >= 0),
    item_discount_rate       NUMERIC(6, 4) NOT NULL CHECK (item_discount_rate >= 0),
    item_total               NUMERIC(12, 2) NOT NULL,
    order_profit             NUMERIC(12, 2) NOT NULL,
    item_profit_ratio        NUMERIC(8, 4) NOT NULL,
    etl_run_id               BIGINT REFERENCES meta.etl_runs (run_id)
);

-- Indexes sized for common analytical filters & API pagination
CREATE INDEX IF NOT EXISTS idx_dataco_fact_order_date   ON dataco.fact_order_items (order_date_key);
CREATE INDEX IF NOT EXISTS idx_dataco_fact_order_id     ON dataco.fact_order_items (order_id);
CREATE INDEX IF NOT EXISTS idx_dataco_fact_product      ON dataco.fact_order_items (product_card_id);
CREATE INDEX IF NOT EXISTS idx_dataco_fact_customer     ON dataco.fact_order_items (customer_id);
CREATE INDEX IF NOT EXISTS idx_dataco_fact_geo          ON dataco.fact_order_items (geo_key);
CREATE INDEX IF NOT EXISTS idx_dataco_fact_ship_mode    ON dataco.fact_order_items (shipping_mode);
CREATE INDEX IF NOT EXISTS idx_dataco_fact_delivery     ON dataco.fact_order_items (delivery_status);
CREATE INDEX IF NOT EXISTS idx_dataco_etl_runs_source   ON meta.etl_runs (source_id, started_at DESC);
