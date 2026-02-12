# Quick Start Guide

Get DataHub running with the hedge fund demo in 5 minutes.

## Prerequisites

- Docker Desktop running (8GB+ RAM allocated)
- Python 3.10+

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

## Step 2: Start DataHub

```bash
datahub docker quickstart
```

Wait for containers to start (3-5 minutes). Verify at http://localhost:9002

Login: `datahub` / `datahub`

## Step 3: Run the Demo

```bash
python run_demo.py
```

This generates sample hedge fund data and emits all metadata to DataHub.

## What Gets Created

| Dataset | Description |
|---------|-------------|
| trades.csv | Trade execution records |
| positions.csv | Portfolio positions |
| securities.csv | Security master data |
| market_data.csv | Prices and market data |
| counterparties.csv | Counterparty information |
| enriched_positions.csv | Derived: positions with P&L |

## Explore in DataHub UI

1. **Search** - Type "trades" to find datasets
2. **Schema** - View columns and descriptions
3. **Stats** - Column-level statistics
4. **Quality** - BCBS 239 data quality assertions
5. **Lineage** - Data flow from source to derived
6. **Governance** - Domains, tags, ownership

## Run Individual Steps

```bash
# Generate sample data only
python pipelines/generate_sample_data.py

# Setup governance only
python pipelines/setup_governance.py

# Run ETL pipeline only
python pipelines/etl_pipeline.py
```

## Generate Documentation

```bash
# Word tutorial with screenshots
python scripts/generate_tutorial.py

# HTML DQ dashboard
python scripts/generate_dq_dashboard.py
```

## Troubleshooting

### Reset DataHub
```bash
datahub docker nuke
datahub docker quickstart
```

### Check Health
```bash
curl http://localhost:8080/health
```

## Next Steps

1. Review `examples/` folder for SDK usage patterns
2. Customize `config/datasets.csv` for your data
3. Add DQ rules in `config/data_quality_rules.csv`
4. See full documentation in `docs/DataHub_SDK_Tutorial_v2.docx`
