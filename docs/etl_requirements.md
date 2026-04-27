# Electricity Maps ETL Requirements and Implementation Summary

This document summarizes the Bronze, Silver, and Gold layers for the Electricity Maps ETL pipeline in this repository.

## A. Bronze Layer — Raw Immutable Data

### What it stores
- Raw API responses exactly as returned by the Electricity Maps API
- Two France (FR) hourly streams:
  - `electricity-flows/history` → Electricity Flows
  - `electricity-mix/past` → Electricity Mix

### Requirements
- Store raw API responses in any format
  - Implemented as raw JSON files under `data/bronze`
- Add minimal metadata:
  - `ingested_at` (ingestion timestamp)
  - `source_url` (API request URL)
- Partition using ingestion timestamp
  - Path layout: `data/bronze/<stream>/year=YYYY/month=MM/day=DD/...`
- No schema enforcement
  - Raw response is preserved in the `data` field without validation

### Example Bronze file path
- `data/bronze/flows/year=2026/month=04/day=27/flows_20260427T090918Z_history.json`

### Example Bronze contents
```json
{
  "ingested_at": "2026-04-27T09:09:18.619258+00:00",
  "source_url": "https://api.electricitymaps.com/v3/electricity-flows/history?zone=FR",
  "zone": "FR",
  "data": {
    "zone": "FR",
    "temporalGranularity": "hourly",
    "unit": "MW",
    "history": [
      {
        "datetime": "2026-04-26T10:00:00.000Z",
        "import": {"BE": 1073, "DE": 268, "ES": 2444, "IT-NO": 369},
        "export": {"CH": 1031, "GB": 2295, "LU": 139}
      }
    ]
  }
}
```

---

## B. Silver Layer — Clean, Structured Delta Tables

### What it stores
- Cleaned, normalized, strongly typed datasets derived from Bronze
- Two Silver tables:
  - Flows table
  - Mix table

### Requirements
- Read Bronze files
  - Implemented from `data/bronze/flows` and `data/bronze/mix`
- Flatten nested JSON structures
  - Nested `import` and `export` objects are exploded into row-level records
  - Mix fuel percentages are flattened
- Convert timestamps to proper datetime types
  - `flow_datetime`, `mix_datetime` are converted to UTC datetimes
  - `date` is normalized for daily partitioning
- Enforce schema and data types
  - `float` for `mw`
  - `datetime` for timestamp fields
  - `str` for zone and fuel fields
- Deduplicate using relevant unique identifiers
  - Flows: `flow_datetime`, `zone`, `direction`, `counterparty_zone`
  - Mix: `mix_datetime`, `zone`, `fuel`
- Store results as both Delta Lake and Parquet
  - Paths under `data/silver/<stream>/parquet` and `data/silver/<stream>/delta`
- Partition using data timestamps
  - Partition columns: `year`, `month`, `day`

### Example Silver storage paths
- `data/silver/flows/parquet/...`
- `data/silver/flows/delta/...`
- `data/silver/mix/parquet/...`
- `data/silver/mix/delta/...`

### Example Silver row schema
- `flow_datetime`: timestamp
- `date`: date
- `year`, `month`, `day`: integers
- `zone`: string
- `direction`: string
- `counterparty_zone`: string
- `mw`: float

### Example Silver rows
#### Flows row example
```json
{
  "flow_datetime": "2026-04-27T00:00:00+00:00",
  "date": "2026-04-27T00:00:00+00:00",
  "zone": "FR",
  "direction": "export",
  "counterparty_zone": "GB",
  "mw": 3683.0,
  "source_url": null,
  "ingested_at": "2026-04-27T09:09:18.619258+00:00"
}
```

#### Mix row example
```json
{
  "mix_datetime": "2026-04-25T16:00:00+00:00",
  "date": "2026-04-25T00:00:00+00:00",
  "zone": "FR",
  "fuel": "battery storage.discharge",
  "mw": 11.773,
  "is_estimated": true,
  "estimation_method": "SANDBOX_MODE_DATA",
  "source_url": null,
  "ingested_at": "2026-04-27T09:09:18.619258+00:00"
}
```

---

## C. Gold Layer — Business-Ready Data Products

### Implemented Data Products
- Data Product 1: Daily Relative Electricity Mix
- Data Product 2: Daily Net Import/Export for France
  - `net_imports`
  - `net_exports`

### Requirements
- Build on top of Silver
- Store in Parquet + Delta Lake
- Use clean, flat schemas (no nesting)
- Include:
  - percentage contribution per energy source
  - zone metadata
  - reference timestamps
  - net MWh calculations

### Gold storage paths
- `data/gold/daily_mix/parquet/...`
- `data/gold/daily_mix/delta/...`
- `data/gold/net_imports/parquet/...`
- `data/gold/net_imports/delta/...`
- `data/gold/net_exports/parquet/...`
- `data/gold/net_exports/delta/...`

### Example Gold schemas
#### Daily Mix
- `date`: timestamp/date
- `zone`: string
- `fuel`: string
- `mix_mw`: float
- `day_total_mw`: float
- `percentage`: float
- `year`, `month`, `day`: integers

#### Net Import/Export
- `date`: timestamp/date
- `zone`: string
- `counterparty_zone`: string
- `imports_mw`: float
- `exports_mw`: float
- `net_mw`: float
- `year`, `month`, `day`: integers

### Example Gold data
#### Daily Mix row example
```json
{
  "date": "2026-04-25T00:00:00+00:00",
  "zone": "FR",
  "fuel": "battery storage.discharge",
  "mix_mw": 11.773,
  "day_total_mw": 69549.023,
  "percentage": 0.0169
}
```

#### Net Export row example
```json
{
  "date": "2026-04-27T00:00:00+00:00",
  "zone": "FR",
  "counterparty_zone": "GB",
  "exports_mw": 30024.0,
  "imports_mw": 0.0,
  "net_mw": -30024.0
}
```

#### Net Import row example
```json
{
  "date": "2026-04-27T00:00:00+00:00",
  "zone": "FR",
  "counterparty_zone": "BE",
  "exports_mw": 0.0,
  "imports_mw": 39076.0,
  "net_mw": 39076.0
}
```

---

## Notes for flow

- Bronze is the raw ingest stage.
- Silver is the clean, typed transform stage.
- Gold is the analytics-ready product stage.
- Use `run_pipeline.py --stage all` to execute Bronze, Silver, and Gold sequentially.
- Use `config/bronze.json`, `config/silver.json`, and `config/gold.json` for stage settings.

## Summary of compliance
- Bronze: raw JSON, ingestion metadata, timestamp partitioning, no schema enforcement ✅
- Silver: read Bronze, flatten, timestamp conversion, type enforcement, dedup, Delta + Parquet, partition by data timestamp ✅
- Gold: daily mix and net import/export, clean flat tables, Delta + Parquet, net MWh and reference timestamps ✅
