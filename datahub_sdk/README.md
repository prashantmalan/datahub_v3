# DataHub SDK for Developers

A framework for integrating DataHub metadata tracking into your data pipelines.

## Quick Start

```python
from datahub_sdk import DataHubClient

# Create client and register a dataset
client = DataHubClient()
client.register_dataset(
    name="data/raw/positions.csv",
    df=positions_df,
    description="Current portfolio positions",
    tags=["position-data", "eod"],
    domain="investment",
)
```

## Installation

The SDK is already included in the project. Just import:

```python
from datahub_sdk import DataHubClient, PipelineContext, track_pipeline
```

## Core Patterns

### Pattern 1: Direct Client Usage

Best for: Scripts, notebooks, simple pipelines.

```python
from datahub_sdk import DataHubClient
from datahub_sdk.models import OperationType

client = DataHubClient()
run_id = client.start_run("my_pipeline")

try:
    # Register source datasets
    client.register_dataset("input.csv", df)
    
    # Transform data...
    result = transform(df)
    
    # Register output with lineage
    client.register_dataset("output.csv", result, tags=["derived"])
    client.emit_lineage(["input.csv"], "output.csv")
    client.record_operation("output.csv", rows_affected=len(result))
    
finally:
    client.end_run()
```

### Pattern 2: Context Manager

Best for: Structured pipelines with automatic cleanup.

```python
from datahub_sdk import PipelineContext

with PipelineContext("daily_etl") as ctx:
    # Load with auto-registration
    positions = ctx.load_dataset("data/raw/positions.csv")
    securities = ctx.load_dataset("data/raw/securities.csv")
    
    # Transform
    enriched = positions.merge(securities, on="security_id")
    
    # Save with auto-lineage
    ctx.save_dataset(
        df=enriched,
        path="data/processed/enriched.csv",
        sources=["data/raw/positions.csv", "data/raw/securities.csv"],
        tags=["derived"],
    )
```

### Pattern 3: Decorators

Best for: Function-based pipelines, Airflow tasks.

```python
from datahub_sdk import track_pipeline, track_step, emit_dataset

@track_pipeline("daily_etl")
def run_etl():
    ...

@track_step(
    sources=["positions.csv", "securities.csv"],
    target="enriched.csv",
)
def enrich_positions(positions_df, securities_df):
    return positions_df.merge(securities_df, on="security_id")

@emit_dataset(
    name="daily_pnl.csv",
    tags=["derived", "performance"],
)
def calculate_pnl(enriched_df):
    return enriched_df.groupby("fund_id").sum()
```

## API Reference

### DataHubClient

Main client for interacting with DataHub.

| Method | Description |
|--------|-------------|
| `register_dataset(name, df, description, tags, owners, domain)` | Register a dataset with full metadata |
| `emit_lineage(sources, target, transformation)` | Create lineage between datasets |
| `apply_tags(dataset, tags)` | Apply tags to a dataset |
| `apply_ownership(dataset, owners)` | Assign owners to a dataset |
| `assign_domain(dataset, domain_id)` | Assign dataset to a domain |
| `emit_assertion(id, dataset, passed, message)` | Record data quality result |
| `record_operation(dataset, operation, rows_affected)` | Record INSERT/UPDATE/DELETE |
| `start_run(name)` / `end_run()` | Track pipeline runs |

### GovernanceManager

Utilities for managing domains, glossary, and governance policies.

```python
from datahub_sdk import GovernanceManager

gov = GovernanceManager()

# Create domains
gov.create_domains([
    {"id": "investment", "name": "Investment", "description": "..."},
    {"id": "risk", "name": "Risk", "description": "..."},
])

# Create glossary terms
gov.create_glossary_term("nav", "Net Asset Value", "Total fund value minus liabilities")

# Apply governance to dataset
gov.apply_governance(
    dataset="positions.csv",
    domain="investment",
    tags=["book-of-record"],
    owners=[{"id": "portfolio-team", "type": "GROUP"}],
)
```

### Models

Type-safe data classes for better developer experience.

```python
from datahub_sdk.models import (
    OwnerInfo,
    OwnershipType,
    DatasetInfo,
    LineageInfo,
    AssertionResult,
)

# Example: Type-safe owner
owner = OwnerInfo(
    id="data-engineering",
    type="GROUP",
    ownership_type=OwnershipType.TECHNICAL_OWNER,
)
```

## Examples

See the `examples/` directory for complete examples:

| File | Description |
|------|-------------|
| `01_basic_registration.py` | Simple dataset registration |
| `02_lineage_tracking.py` | Creating data lineage |
| `03_using_decorators.py` | Decorator patterns |
| `04_context_managers.py` | Context manager patterns |
| `05_quick_start.py` | Complete ETL patterns |

## Error Handling

The SDK handles errors gracefully:

```python
with PipelineContext("risky_pipeline") as ctx:
    try:
        result = risky_operation()
        ctx.save_dataset(result, "output.csv")
    except Exception as e:
        # Pipeline context still cleans up properly
        raise
```

## Testing

For dry-run testing without DataHub:

```python
# Option 1: Context manager
with PipelineContext("test", emit_to_datahub=False) as ctx:
    ...

# Option 2: Client
client = DataHubClient(auto_test_connection=False)

# Option 3: Command line
python my_pipeline.py --dry-run
```

## Configuration

Default configuration in `config/settings.py`:

```python
DATAHUB_GMS_URL = "http://localhost:8080"  # DataHub GMS endpoint
PLATFORM = "file"                           # Data platform type
ENV = "PROD"                                # Environment
```

Override when creating client:

```python
client = DataHubClient(
    gms_url="http://datahub-prod:8080",
    platform="s3",
    env="PROD",
)
```

## Best Practices

1. **Always use run tracking** for audit trail:
   ```python
   run_id = client.start_run("my_pipeline")
   try:
       ...
   finally:
       client.end_run()
   ```

2. **Register source datasets** before emitting lineage:
   ```python
   client.register_dataset("source.csv", source_df)
   client.register_dataset("output.csv", output_df)
   client.emit_lineage(["source.csv"], "output.csv")  # Now safe
   ```

3. **Use descriptive dataset names** with paths:
   ```python
   # Good
   client.register_dataset("data/processed/daily_pnl.csv", df)
   
   # Less clear
   client.register_dataset("daily_pnl", df)
   ```

4. **Add data quality assertions** for critical datasets:
   ```python
   null_count = df["key_field"].isna().sum()
   client.emit_assertion(
       "no_null_keys",
       "my_dataset.csv",
       passed=(null_count == 0),
       message=f"Null count: {null_count}",
   )
   ```

## Support

- DataHub UI: http://localhost:9002
- DataHub Docs: https://datahubproject.io/docs/
- SDK Source: `datahub_sdk/`
