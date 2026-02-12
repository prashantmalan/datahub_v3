# DataHub Metadata Management SDK

A Python SDK for managing metadata in DataHub, designed for hedge fund data governance with BCBS 239 compliance.

## Features

- **Dataset Registration** - Automatic schema inference and metadata emission
- **Data Quality (BCBS 239)** - Column-level assertions with 7 quality dimensions
- **Data Lineage** - Source-to-target tracking with transformations
- **Profile Statistics** - Populate DataHub Stats tab with column metrics
- **Governance** - Domains, tags, ownership, glossary terms
- **Audit Logging** - Track all metadata operations
- **CSV Configuration** - Static metadata managed in CSV files

## Quick Start

### 1. Prerequisites

- Docker Desktop with WSL2 backend (8GB+ RAM)
- Python 3.10+

### 2. Install

```bash
cd datahub_v3
pip install -r requirements.txt
playwright install chromium  # For tutorial generation
```

### 3. Start DataHub

```bash
datahub docker quickstart
```

Wait 3-5 minutes. Access UI at http://localhost:9002 (login: datahub/datahub)

### 4. Run Demo

```bash
# Generate sample data and run complete pipeline
python run_demo.py

# Or run steps individually:
python pipelines/generate_sample_data.py  # Generate hedge fund sample data
python pipelines/setup_governance.py       # Setup domains, tags, glossary
python pipelines/etl_pipeline.py           # Run ETL with metadata emission
```

## Project Structure

```
datahub_v3/
├── datahub_sdk/              # Core SDK
│   ├── client.py             # DataHubClient - main interface
│   ├── data_quality.py       # BCBS 239 DQ framework
│   ├── profiling.py          # Dataset profiling for Stats tab
│   ├── config_loader.py      # CSV configuration loader
│   ├── audit.py              # Audit logging
│   ├── governance.py         # Domain, tag, ownership helpers
│   └── decorators.py         # @track_lineage decorator
│
├── config/                   # Static configuration (CSV)
│   ├── domains.csv           # Business domains
│   ├── tags.csv              # Tag definitions
│   ├── datasets.csv          # Dataset metadata
│   ├── data_quality_rules.csv # DQ rules per dataset
│   ├── glossary_terms.csv    # Business glossary
│   └── ownership_mapping.csv # Dataset owners
│
├── pipelines/                # ETL pipelines
│   ├── etl_pipeline.py       # Main ETL with SDK integration
│   ├── generate_sample_data.py
│   └── setup_governance.py
│
├── examples/                 # Usage examples
│   ├── 01_basic_registration.py
│   ├── 02_lineage_tracking.py
│   └── ...
│
├── scripts/                  # Utility scripts
│   ├── generate_tutorial.py  # Word doc with screenshots
│   └── generate_dq_dashboard.py # HTML DQ report
│
├── docs/                     # Generated documentation
│   ├── DataHub_SDK_Tutorial_v2.docx
│   └── screenshots/
│
└── data/                     # Sample data (generated)
    ├── raw/
    └── processed/
```

## SDK Usage

### Basic Dataset Registration

```python
from datahub_sdk import DataHubClient
import pandas as pd

client = DataHubClient()
df = pd.read_csv("trades.csv")

client.register_dataset(
    name="trades.csv",
    df=df,
    description="Trade execution records",
)
```

### Full Metadata Emission

```python
client.emit_metadata(
    dataset="trades.csv",
    df=df,
    description="Trade execution records",
    tags=["trading", "bcbs239-critical"],
    domain="trading",
    emit_profile=True,      # Populate Stats tab
    run_dq_checks=True,     # Run BCBS 239 DQ rules
    use_config=True,        # Load from CSV config
)
```

### Data Lineage

```python
# Derived dataset with lineage
client.emit_metadata(
    dataset="enriched_positions.csv",
    df=enriched_df,
    sources=["positions.csv", "securities.csv", "market_data.csv"],
    transformation="JOIN positions with securities, calculate P&L",
)
```

### Data Quality Assertions

```python
# Run quality checks (BCBS 239 dimensions)
results = client.run_quality_checks(df, "trades.csv")

# Emit individual assertion
client.emit_assertion(
    assertion_id="trades_not_null_trade_id",
    dataset="trades.csv",
    passed=True,
    column="trade_id",
    dimension="completeness",
    total_rows=200,
    passed_rows=200,
    failed_rows=0,
    score=100.0,
)
```

## BCBS 239 Data Quality Dimensions

| Dimension | Description | Example Rules |
|-----------|-------------|---------------|
| Completeness | Required fields populated | not_null checks |
| Uniqueness | Key columns unique | unique_trade_id |
| Validity | Valid formats/ranges | date format, numeric range |
| Accuracy | No outliers/anomalies | statistical outlier detection |
| Timeliness | Data is current | no future dates |
| Conformity | Matches standards | ISIN format, currency codes |
| Consistency | Cross-field logic | quantity * price = notional |

## Configuration Files

### config/datasets.csv
```csv
dataset_name,domain,tags,source_system,refresh_frequency,sla_time,criticality
trades.csv,trading,"raw,bcbs239-critical",OMS,daily,06:00,high
positions.csv,investment,"book-of-record,raw",PMS,daily,07:00,critical
```

### config/data_quality_rules.csv
```csv
dataset_pattern,rule_type,column,parameters,severity,dimension
trades.*,not_null,trade_id,,critical,completeness
trades.*,unique,trade_id,,critical,uniqueness
trades.*,date_valid,trade_date,,high,validity
```

## Generate Documentation

```bash
# Generate Word tutorial with screenshots
python scripts/generate_tutorial.py

# Generate HTML DQ dashboard
python scripts/generate_dq_dashboard.py
```

## API Reference

### DataHubClient Methods

| Method | Description |
|--------|-------------|
| `register_dataset(name, df, ...)` | Register dataset with schema |
| `emit_metadata(dataset, df, ...)` | Full metadata emission |
| `emit_lineage(sources, target)` | Create lineage relationships |
| `emit_profile(df, dataset)` | Emit profile statistics |
| `emit_assertion(...)` | Emit DQ assertion result |
| `run_quality_checks(df, dataset)` | Run all DQ rules |
| `apply_tags(dataset, tags)` | Apply tags |
| `assign_domain(dataset, domain)` | Assign to domain |
| `start_run() / end_run()` | Pipeline run tracking |

## Troubleshooting

### DataHub Not Starting
```bash
datahub docker nuke
datahub docker quickstart
```

### Check Container Status
```bash
docker ps
```

### Verify API Connection
```bash
curl http://localhost:8080/health
```

## License

MIT License - See LICENSE file

### Dry Run (No DataHub)
```powershell
python pipelines/etl_pipeline.py --dry-run
```

### Setup Governance Only
```powershell
python pipelines/setup_governance.py
```

## Troubleshooting

### DataHub won't start
- Increase Docker memory to 8GB+ (Settings → Resources)
- Check if ports 9002, 8080. 3306, 9200, 9092 are available

### Connection errors
- Ensure DataHub is fully started: `curl http://localhost:8080/health`
- Check Docker containers: `docker ps`

### Reset DataHub
```powershell
datahub docker quickstart --stop
datahub docker quickstart
```

## Links

- [DataHub Documentation](https://datahubproject.io/docs/)
- [DataHub Python SDK](https://datahubproject.io/docs/metadata-ingestion/as-a-library)
- [DataHub GitHub](https://github.com/datahub-project/datahub)
