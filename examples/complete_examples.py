"""
DataHub SDK - Complete Developer Examples

This file contains examples for EVERY functionality in the SDK.
Copy and adapt these patterns for your own pipelines.

Run this file to see all examples in action (requires DataHub running):
    python examples/complete_examples.py
"""
import pandas as pd
from pathlib import Path
from datetime import datetime

# Create sample data directory
DATA_DIR = Path("example_data")
DATA_DIR.mkdir(exist_ok=True)


# =============================================================================
# SECTION 1: DATAHUB CLIENT - BASIC USAGE
# =============================================================================

def example_1_1_create_client():
    """
    1.1 Creating a DataHub Client
    
    The client is your main interface to DataHub.
    """
    from datahub_sdk import DataHubClient
    
    # Default connection (localhost:8080)
    client = DataHubClient()
    
    # Custom connection
    client = DataHubClient(
        gms_url="http://localhost:8080",  # DataHub server
        platform="file",                   # Platform type (file, s3, snowflake, etc.)
        env="PROD",                        # Environment
    )
    
    # Test connection
    if client.is_connected:
        print("✓ Connected to DataHub!")
    
    return client


def example_1_2_context_manager():
    """
    1.2 Using Client as Context Manager
    
    Context managers ensure proper cleanup.
    """
    from datahub_sdk import DataHubClient
    
    with DataHubClient() as client:
        # Client is automatically cleaned up when block exits
        client.register_dataset("test.csv", pd.DataFrame({"a": [1, 2, 3]}))
    
    print("✓ Client properly closed")


# =============================================================================
# SECTION 2: DATASET REGISTRATION
# =============================================================================

def example_2_1_simple_registration():
    """
    2.1 Simple Dataset Registration
    
    Just provide name and DataFrame - schema is auto-inferred.
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    # Create sample data
    df = pd.DataFrame({
        "id": [1, 2, 3],
        "name": ["Alice", "Bob", "Charlie"],
        "value": [100.5, 200.75, 300.25],
    })
    
    # Register - schema inferred automatically
    client.register_dataset("example_data/simple.csv", df)
    
    print("✓ Simple registration complete")


def example_2_2_registration_with_description():
    """
    2.2 Registration with Description
    
    Add a description for discoverability.
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    df = pd.DataFrame({
        "security_id": ["SEC001", "SEC002"],
        "price": [150.0, 380.0],
    })
    
    client.register_dataset(
        name="example_data/securities.csv",
        df=df,
        description="Security master data with current prices. Updated daily from Bloomberg.",
    )
    
    print("✓ Registration with description complete")


def example_2_3_registration_with_custom_properties():
    """
    2.3 Registration with Custom Properties
    
    Add arbitrary key-value metadata.
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    df = pd.DataFrame({"date": ["2026-01-01"], "value": [100]})
    
    client.register_dataset(
        name="example_data/positions.csv",
        df=df,
        description="Daily position snapshot",
        custom_properties={
            "source_system": "Portfolio Management System",
            "refresh_frequency": "daily",
            "data_classification": "internal",
            "owner_email": "data-team@company.com",
            "sla": "6:00 PM EST",
            "row_count": str(len(df)),
        },
    )
    
    print("✓ Registration with custom properties complete")


def example_2_4_registration_with_tags():
    """
    2.4 Registration with Tags
    
    Tags are created automatically if they don't exist.
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    df = pd.DataFrame({"customer_id": [1], "name": ["John"], "ssn": ["123-45-6789"]})
    
    client.register_dataset(
        name="example_data/customers.csv",
        df=df,
        description="Customer master data",
        tags=[
            "pii",              # Contains personal information
            "sensitive",        # Requires access control
            "master-data",      # Reference data
            "gdpr-relevant",    # Regulatory tag
        ],
    )
    
    print("✓ Registration with tags complete")


def example_2_5_registration_with_ownership():
    """
    2.5 Registration with Ownership
    
    Assign technical and business owners.
    """
    from datahub_sdk import DataHubClient
    from datahub_sdk.models import OwnerInfo, OwnershipType
    
    client = DataHubClient()
    
    df = pd.DataFrame({"trade_id": [1], "notional": [1000000]})
    
    # Option 1: Using dictionaries (simpler)
    client.register_dataset(
        name="example_data/trades_v1.csv",
        df=df,
        owners=[
            {"id": "data-engineering", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
            {"id": "trading-desk", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
            {"id": "john.smith", "type": "USER", "ownership_type": "DATA_STEWARD"},
        ],
    )
    
    # Option 2: Using OwnerInfo objects (type-safe)
    client.register_dataset(
        name="example_data/trades_v2.csv",
        df=df,
        owners=[
            OwnerInfo("data-engineering", "GROUP", OwnershipType.TECHNICAL_OWNER),
            OwnerInfo("trading-desk", "GROUP", OwnershipType.BUSINESS_OWNER),
        ],
    )
    
    print("✓ Registration with ownership complete")


def example_2_6_registration_with_domain():
    """
    2.6 Registration with Domain Assignment
    
    Organize datasets into business domains.
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    # First, create the domain (only needed once)
    client.create_domain(
        domain_id="trading",
        name="Trading",
        description="Trade execution and order management data",
    )
    
    # Register dataset and assign to domain
    df = pd.DataFrame({"order_id": [1], "status": ["filled"]})
    
    client.register_dataset(
        name="example_data/orders.csv",
        df=df,
        description="Order management data",
        domain="trading",  # Assign to trading domain
    )
    
    print("✓ Registration with domain complete")


def example_2_7_full_registration():
    """
    2.7 Full Registration (All Options)
    
    Complete example with all metadata.
    """
    from datahub_sdk import DataHubClient
    from datahub_sdk.models import OwnerInfo, OwnershipType
    
    client = DataHubClient()
    
    # Create domain first
    client.create_domain("investment", "Investment", "Portfolio and P&L data")
    
    # Sample data
    df = pd.DataFrame({
        "position_id": ["POS001", "POS002", "POS003"],
        "fund_id": ["FUND_A", "FUND_A", "FUND_B"],
        "security_id": ["SEC001", "SEC002", "SEC001"],
        "quantity": [1000, -500, 2000],
        "market_value": [150000, -190000, 300000],
        "unrealized_pnl": [5000, -2000, 15000],
    })
    
    # Full registration
    client.register_dataset(
        name="example_data/enriched_positions.csv",
        df=df,
        description="""
# Enriched Positions

Positions enriched with current market values and P&L calculations.

## Data Sources
- positions.csv: Raw position data
- securities.csv: Security master
- market_data.csv: Current prices

## Key Metrics
| Field | Description |
|-------|-------------|
| market_value | Quantity × Current Price |
| unrealized_pnl | Market Value - Cost Basis |

## Refresh Schedule
Daily at 6:00 PM EST after market close.
        """,
        tags=["derived", "portfolio-analytics", "eod", "book-of-record"],
        owners=[
            OwnerInfo("data-engineering", "GROUP", OwnershipType.TECHNICAL_OWNER),
            OwnerInfo("portfolio-management", "GROUP", OwnershipType.BUSINESS_OWNER),
            OwnerInfo("risk-management", "GROUP", OwnershipType.DATA_STEWARD),
        ],
        domain="investment",
        custom_properties={
            "transformation": "JOIN + P&L calculation",
            "upstream_count": "3",
            "refresh_frequency": "daily",
            "sla": "18:00 EST",
            "data_quality_score": "98.5",
        },
    )
    
    print("✓ Full registration complete")


# =============================================================================
# SECTION 3: DATA LINEAGE
# =============================================================================

def example_3_1_simple_lineage():
    """
    3.1 Simple Lineage (One Source → One Target)
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    # Register datasets first
    source_df = pd.DataFrame({"raw_value": [1, 2, 3]})
    target_df = pd.DataFrame({"cleaned_value": [1, 2, 3]})
    
    client.register_dataset("example_data/raw_input.csv", source_df)
    client.register_dataset("example_data/cleaned_output.csv", target_df)
    
    # Emit lineage
    client.emit_lineage(
        sources=["example_data/raw_input.csv"],
        target="example_data/cleaned_output.csv",
    )
    
    print("✓ Simple lineage complete")


def example_3_2_multi_source_lineage():
    """
    3.2 Multi-Source Lineage (Many Sources → One Target)
    
    Common pattern for JOINs and aggregations.
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    # Register source datasets
    positions = pd.DataFrame({"security_id": ["S1"], "quantity": [100]})
    securities = pd.DataFrame({"security_id": ["S1"], "name": ["Apple"]})
    prices = pd.DataFrame({"security_id": ["S1"], "price": [150.0]})
    
    client.register_dataset("example_data/positions_raw.csv", positions)
    client.register_dataset("example_data/securities_raw.csv", securities)
    client.register_dataset("example_data/prices_raw.csv", prices)
    
    # Register derived dataset
    enriched = pd.DataFrame({
        "security_id": ["S1"],
        "name": ["Apple"],
        "quantity": [100],
        "market_value": [15000.0],
    })
    client.register_dataset("example_data/enriched_output.csv", enriched)
    
    # Emit multi-source lineage
    client.emit_lineage(
        sources=[
            "example_data/positions_raw.csv",
            "example_data/securities_raw.csv",
            "example_data/prices_raw.csv",
        ],
        target="example_data/enriched_output.csv",
        transformation="JOIN on security_id + calculate market_value",
    )
    
    print("✓ Multi-source lineage complete")


def example_3_3_chained_lineage():
    """
    3.3 Chained Lineage (A → B → C)
    
    Show multiple transformation steps.
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    # Layer 1: Raw
    raw = pd.DataFrame({"value": [1, 2, 3]})
    client.register_dataset("example_data/layer1_raw.csv", raw, tags=["raw"])
    
    # Layer 2: Cleaned
    cleaned = raw.copy()
    client.register_dataset("example_data/layer2_cleaned.csv", cleaned, tags=["staging"])
    client.emit_lineage(
        sources=["example_data/layer1_raw.csv"],
        target="example_data/layer2_cleaned.csv",
        transformation="Data cleaning and validation",
    )
    
    # Layer 3: Aggregated
    aggregated = pd.DataFrame({"total": [cleaned["value"].sum()]})
    client.register_dataset("example_data/layer3_aggregated.csv", aggregated, tags=["derived"])
    client.emit_lineage(
        sources=["example_data/layer2_cleaned.csv"],
        target="example_data/layer3_aggregated.csv",
        transformation="SUM aggregation",
    )
    
    # In DataHub you'll see: raw → cleaned → aggregated
    print("✓ Chained lineage complete")


# =============================================================================
# SECTION 4: OPERATIONS & RUN TRACKING
# =============================================================================

def example_4_1_record_operation():
    """
    4.1 Record Data Operations
    
    Track INSERT, UPDATE, DELETE for freshness monitoring.
    """
    from datahub_sdk import DataHubClient
    from datahub_sdk.models import OperationType
    
    client = DataHubClient()
    
    df = pd.DataFrame({"id": [1, 2, 3]})
    client.register_dataset("example_data/operations_demo.csv", df)
    
    # Record INSERT
    client.record_operation(
        dataset="example_data/operations_demo.csv",
        operation=OperationType.INSERT,
        rows_affected=len(df),
        custom_properties={"source": "daily_batch"},
    )
    
    # Record UPDATE
    client.record_operation(
        dataset="example_data/operations_demo.csv",
        operation=OperationType.UPDATE,
        rows_affected=1,
    )
    
    # Record DELETE
    client.record_operation(
        dataset="example_data/operations_demo.csv",
        operation="DELETE",  # String also works
        rows_affected=5,
    )
    
    print("✓ Operations recorded")


def example_4_2_pipeline_run_tracking():
    """
    4.2 Track Pipeline Runs
    
    All operations tagged with a unique run ID.
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    # Start a tracked run
    run_id = client.start_run("my_daily_pipeline")
    print(f"Started run: {run_id}")
    
    try:
        # All operations now include run_id
        df = pd.DataFrame({"x": [1, 2, 3]})
        client.register_dataset("example_data/run_tracked.csv", df)
        
        # Check current run
        print(f"Current run ID: {client.current_run_id}")
        
    finally:
        # End the run
        client.end_run()
    
    print("✓ Pipeline run tracking complete")


# =============================================================================
# SECTION 5: TAGS
# =============================================================================

def example_5_1_apply_tags():
    """
    5.1 Apply Tags to Dataset
    
    Tags are created automatically if they don't exist.
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    df = pd.DataFrame({"data": [1]})
    client.register_dataset("example_data/tagged_data.csv", df)
    
    # Apply single tag
    client.apply_tags("example_data/tagged_data.csv", ["important"])
    
    # Apply multiple tags
    client.apply_tags(
        "example_data/tagged_data.csv",
        ["pii", "sensitive", "gdpr", "production"],
    )
    
    print("✓ Tags applied")


# =============================================================================
# SECTION 6: OWNERSHIP
# =============================================================================

def example_6_1_apply_ownership():
    """
    6.1 Apply Ownership to Dataset
    """
    from datahub_sdk import DataHubClient
    from datahub_sdk.models import OwnerInfo, OwnershipType
    
    client = DataHubClient()
    
    df = pd.DataFrame({"data": [1]})
    client.register_dataset("example_data/owned_data.csv", df)
    
    # Apply ownership
    client.apply_ownership(
        dataset="example_data/owned_data.csv",
        owners=[
            # Technical owner - who maintains the data
            OwnerInfo("data-engineering", "GROUP", OwnershipType.TECHNICAL_OWNER),
            
            # Business owner - who is accountable for the data
            OwnerInfo("finance-team", "GROUP", OwnershipType.BUSINESS_OWNER),
            
            # Data steward - who ensures data quality
            OwnerInfo("jane.doe", "USER", OwnershipType.DATA_STEWARD),
            
            # Producer - who creates the data
            OwnerInfo("etl-service", "USER", OwnershipType.PRODUCER),
        ],
    )
    
    print("✓ Ownership applied")


# =============================================================================
# SECTION 7: DOMAINS
# =============================================================================

def example_7_1_create_domain():
    """
    7.1 Create a Domain
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    # Create domain
    domain_urn = client.create_domain(
        domain_id="risk_management",
        name="Risk Management",
        description="Risk analytics, exposure monitoring, and regulatory reporting data.",
    )
    
    print(f"Created domain: {domain_urn}")


def example_7_2_assign_domain():
    """
    7.2 Assign Dataset to Domain
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    # Create domain first
    client.create_domain("compliance", "Compliance", "Regulatory and compliance data")
    
    # Register and assign
    df = pd.DataFrame({"data": [1]})
    client.register_dataset("example_data/compliance_report.csv", df)
    
    # Assign to domain
    client.assign_domain("example_data/compliance_report.csv", "compliance")
    
    print("✓ Domain assigned")


# =============================================================================
# SECTION 8: DATA QUALITY ASSERTIONS
# =============================================================================

def example_8_1_simple_assertion():
    """
    8.1 Simple Data Quality Assertion
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    df = pd.DataFrame({"id": [1, 2, 3], "value": [100, None, 300]})
    client.register_dataset("example_data/quality_check.csv", df)
    
    # Check for null values
    null_count = df["value"].isna().sum()
    
    client.emit_assertion(
        assertion_id="no_null_values",
        dataset="example_data/quality_check.csv",
        passed=(null_count == 0),
        message=f"Found {null_count} null values in 'value' column",
    )
    
    print("✓ Assertion emitted")


def example_8_2_multiple_assertions():
    """
    8.2 Multiple Data Quality Checks
    """
    from datahub_sdk import DataHubClient
    
    client = DataHubClient()
    
    df = pd.DataFrame({
        "id": [1, 2, 3],
        "amount": [100, 200, -50],
        "date": ["2026-01-01", "2026-01-02", "2026-01-03"],
    })
    client.register_dataset("example_data/multi_quality.csv", df)
    
    # Assertion 1: No null IDs
    client.emit_assertion(
        assertion_id="id_not_null",
        dataset="example_data/multi_quality.csv",
        passed=df["id"].notna().all(),
        message="All IDs are present",
    )
    
    # Assertion 2: Amount is positive
    negative_count = (df["amount"] < 0).sum()
    client.emit_assertion(
        assertion_id="amount_positive",
        dataset="example_data/multi_quality.csv",
        passed=(negative_count == 0),
        message=f"Found {negative_count} negative amounts",
    )
    
    # Assertion 3: Row count check
    client.emit_assertion(
        assertion_id="min_row_count",
        dataset="example_data/multi_quality.csv",
        passed=(len(df) >= 3),
        message=f"Row count: {len(df)} (minimum: 3)",
    )
    
    # Assertion 4: Unique IDs
    is_unique = df["id"].is_unique
    client.emit_assertion(
        assertion_id="unique_ids",
        dataset="example_data/multi_quality.csv",
        passed=is_unique,
        message=f"IDs are {'unique' if is_unique else 'not unique'}",
    )
    
    print("✓ Multiple assertions emitted")


# =============================================================================
# SECTION 9: DECORATORS
# =============================================================================

def example_9_1_track_pipeline_decorator():
    """
    9.1 @track_pipeline Decorator
    
    Automatically tracks pipeline start/end.
    """
    from datahub_sdk import track_pipeline
    
    @track_pipeline("example_decorated_pipeline")
    def my_etl_function():
        """This function is automatically tracked."""
        print("  Running ETL logic...")
        return pd.DataFrame({"result": [42]})
    
    # Run the decorated function
    result = my_etl_function()
    print(f"✓ Decorated pipeline returned: {result.to_dict()}")


def example_9_2_track_step_decorator():
    """
    9.2 @track_step Decorator
    
    Auto-emit lineage for a transformation step.
    """
    from datahub_sdk import DataHubClient, track_step
    from datahub_sdk.decorators import set_client
    
    # Set up client for decorators
    client = DataHubClient()
    set_client(client)
    
    # Register source datasets
    positions = pd.DataFrame({"security_id": ["S1"], "quantity": [100]})
    securities = pd.DataFrame({"security_id": ["S1"], "price": [150]})
    client.register_dataset("example_data/step_positions.csv", positions)
    client.register_dataset("example_data/step_securities.csv", securities)
    
    @track_step(
        sources=["example_data/step_positions.csv", "example_data/step_securities.csv"],
        target="example_data/step_enriched.csv",
        tags=["derived"],
    )
    def enrich_data(pos_df, sec_df):
        """Lineage emitted automatically when this completes."""
        return pos_df.merge(sec_df, on="security_id")
    
    result = enrich_data(positions, securities)
    client.register_dataset("example_data/step_enriched.csv", result)
    
    print("✓ Step decorator complete")


def example_9_3_emit_dataset_decorator():
    """
    9.3 @emit_dataset Decorator
    
    Auto-register the returned DataFrame.
    """
    from datahub_sdk import emit_dataset
    
    @emit_dataset(
        name="example_data/auto_registered.csv",
        description="This was auto-registered by a decorator",
        tags=["auto", "generated"],
        domain="investment",
    )
    def create_summary():
        """Return value is automatically registered with DataHub."""
        return pd.DataFrame({
            "metric": ["total", "average"],
            "value": [1000, 333.33],
        })
    
    result = create_summary()
    print(f"✓ Auto-registered dataset with {len(result)} rows")


def example_9_4_emit_lineage_decorator():
    """
    9.4 @emit_lineage Decorator
    
    Emit lineage after function completes.
    """
    from datahub_sdk import DataHubClient, emit_lineage
    from datahub_sdk.decorators import set_client
    
    client = DataHubClient()
    set_client(client)
    
    @emit_lineage(
        sources=["example_data/source_a.csv", "example_data/source_b.csv"],
        target="example_data/lineage_output.csv",
        transformation="Merge and aggregate",
    )
    def transform_data():
        """Lineage emitted automatically."""
        return pd.DataFrame({"combined": [1, 2, 3]})
    
    transform_data()
    print("✓ Lineage decorator complete")


# =============================================================================
# SECTION 10: CONTEXT MANAGERS
# =============================================================================

def example_10_1_pipeline_context():
    """
    10.1 PipelineContext - Structured Pipeline Tracking
    """
    from datahub_sdk import PipelineContext
    
    with PipelineContext("example_context_pipeline") as ctx:
        # Load using context helper
        df = pd.DataFrame({"x": [1, 2, 3]})
        
        # Save with automatic lineage
        ctx.save_dataset(
            df=df,
            path="example_data/context_output.csv",
            sources=[],  # No sources for this example
            tags=["example"],
        )
        
        # Emit assertion
        ctx.emit_assertion(
            assertion_id="context_check",
            dataset="example_data/context_output.csv",
            passed=True,
            message="Data quality OK",
        )
    
    print(f"✓ Pipeline context complete (run: {ctx.run_id})")


def example_10_2_step_context():
    """
    10.2 StepContext - Track Individual Steps
    """
    from datahub_sdk import PipelineContext
    from datahub_sdk.context import StepContext
    
    with PipelineContext("multi_step_pipeline") as pipeline:
        
        with StepContext(pipeline, "load_data") as step:
            raw_df = pd.DataFrame({"value": [10, 20, 30]})
            step.register_dataset("example_data/step1_raw.csv", raw_df)
        
        with StepContext(pipeline, "transform") as step:
            transformed = raw_df * 2
            step.register_dataset(
                "example_data/step2_transformed.csv",
                transformed,
                sources=["example_data/step1_raw.csv"],
            )
        
        with StepContext(pipeline, "aggregate") as step:
            final = pd.DataFrame({"total": [transformed.sum().sum()]})
            step.register_dataset(
                "example_data/step3_final.csv",
                final,
                sources=["example_data/step2_transformed.csv"],
            )
    
    print("✓ Step contexts complete")


def example_10_3_dry_run_mode():
    """
    10.3 Dry Run Mode (No DataHub Emission)
    
    For testing without connecting to DataHub.
    """
    from datahub_sdk import PipelineContext
    
    # Set emit_to_datahub=False for testing
    with PipelineContext("test_pipeline", emit_to_datahub=False) as ctx:
        df = pd.DataFrame({"test": [1, 2, 3]})
        ctx.save_dataset(df, "example_data/test.csv")  # No-op
    
    print("✓ Dry run complete (no data sent to DataHub)")


# =============================================================================
# SECTION 11: GOVERNANCE MANAGER
# =============================================================================

def example_11_1_create_domains():
    """
    11.1 Create Multiple Domains
    """
    from datahub_sdk import GovernanceManager
    from datahub_sdk.models import DomainInfo
    
    gov = GovernanceManager()
    
    # Using dictionaries
    gov.create_domains([
        {"id": "trading", "name": "Trading", "description": "Trade execution data"},
        {"id": "risk", "name": "Risk", "description": "Risk analytics"},
    ])
    
    # Using DomainInfo objects
    gov.create_domains([
        DomainInfo("operations", "Operations", "Back office data"),
        DomainInfo("compliance", "Compliance", "Regulatory data"),
    ])
    
    print("✓ Domains created")


def example_11_2_create_glossary():
    """
    11.2 Create Glossary Terms
    """
    from datahub_sdk import GovernanceManager
    from datahub_sdk.models import GlossaryTermInfo
    
    gov = GovernanceManager()
    
    # Create a glossary group
    gov.create_glossary_group(
        group_id="financial_terms",
        name="Financial Terms",
        description="Common financial terminology",
    )
    
    # Create terms in the group
    gov.create_glossary_terms([
        GlossaryTermInfo(
            id="nav",
            name="Net Asset Value (NAV)",
            definition="Total value of fund assets minus liabilities. "
                      "Calculated daily after market close.",
            group="financial_terms",
        ),
        GlossaryTermInfo(
            id="aum",
            name="Assets Under Management (AUM)",
            definition="Total market value of assets managed by the fund.",
            group="financial_terms",
        ),
        GlossaryTermInfo(
            id="var",
            name="Value at Risk (VaR)",
            definition="Maximum expected loss over a time period at a confidence level. "
                      "Common: 1-day 95% or 10-day 99%.",
            group="financial_terms",
        ),
    ])
    
    print("✓ Glossary created")


def example_11_3_apply_governance():
    """
    11.3 Apply Governance to Dataset
    """
    from datahub_sdk import GovernanceManager, DataHubClient
    from datahub_sdk.models import OwnerInfo, OwnershipType
    
    # First register a dataset
    client = DataHubClient()
    df = pd.DataFrame({"id": [1], "value": [100]})
    client.register_dataset("example_data/governed_data.csv", df)
    
    # Apply governance
    gov = GovernanceManager()
    
    gov.apply_governance(
        dataset="example_data/governed_data.csv",
        domain="trading",
        tags=["production", "critical", "daily-refresh"],
        owners=[
            OwnerInfo("data-engineering", "GROUP", OwnershipType.TECHNICAL_OWNER),
            OwnerInfo("trading-desk", "GROUP", OwnershipType.BUSINESS_OWNER),
        ],
        documentation="""
# Governed Data

This dataset has full governance applied.

## Usage
Use for daily trading analytics.

## Access
Contact data-engineering for access requests.
        """,
    )
    
    print("✓ Governance applied")


def example_11_4_quick_hedge_fund_setup():
    """
    11.4 Quick Setup for Hedge Fund
    
    Pre-configured governance for hedge funds.
    """
    from datahub_sdk import GovernanceManager
    
    gov = GovernanceManager()
    
    # This creates domains, glossary groups, and common terms
    gov.setup_hedge_fund_governance()
    
    print("✓ Hedge fund governance setup complete")


# =============================================================================
# RUN ALL EXAMPLES
# =============================================================================

def run_all_examples():
    """Run all examples (requires DataHub running)."""
    from datahub_sdk import DataHubClient
    
    print("\n" + "="*70)
    print("DataHub SDK - Complete Developer Examples")
    print("="*70)
    
    # Test connection first
    client = DataHubClient()
    if not client.is_connected:
        print("\n⚠️  DataHub is not running. Start it with:")
        print("   datahub docker quickstart")
        print("\nRunning in description mode only...")
        return
    
    examples = [
        ("1.1 Create Client", example_1_1_create_client),
        ("1.2 Context Manager", example_1_2_context_manager),
        ("2.1 Simple Registration", example_2_1_simple_registration),
        ("2.2 With Description", example_2_2_registration_with_description),
        ("2.3 Custom Properties", example_2_3_registration_with_custom_properties),
        ("2.4 With Tags", example_2_4_registration_with_tags),
        ("2.5 With Ownership", example_2_5_registration_with_ownership),
        ("2.6 With Domain", example_2_6_registration_with_domain),
        ("2.7 Full Registration", example_2_7_full_registration),
        ("3.1 Simple Lineage", example_3_1_simple_lineage),
        ("3.2 Multi-Source Lineage", example_3_2_multi_source_lineage),
        ("3.3 Chained Lineage", example_3_3_chained_lineage),
        ("4.1 Record Operations", example_4_1_record_operation),
        ("4.2 Pipeline Run Tracking", example_4_2_pipeline_run_tracking),
        ("5.1 Apply Tags", example_5_1_apply_tags),
        ("6.1 Apply Ownership", example_6_1_apply_ownership),
        ("7.1 Create Domain", example_7_1_create_domain),
        ("7.2 Assign Domain", example_7_2_assign_domain),
        ("8.1 Simple Assertion", example_8_1_simple_assertion),
        ("8.2 Multiple Assertions", example_8_2_multiple_assertions),
        ("9.1 Track Pipeline Decorator", example_9_1_track_pipeline_decorator),
        ("9.2 Track Step Decorator", example_9_2_track_step_decorator),
        ("9.3 Emit Dataset Decorator", example_9_3_emit_dataset_decorator),
        ("9.4 Emit Lineage Decorator", example_9_4_emit_lineage_decorator),
        ("10.1 Pipeline Context", example_10_1_pipeline_context),
        ("10.2 Step Context", example_10_2_step_context),
        ("10.3 Dry Run Mode", example_10_3_dry_run_mode),
        ("11.1 Create Domains", example_11_1_create_domains),
        ("11.2 Create Glossary", example_11_2_create_glossary),
        ("11.3 Apply Governance", example_11_3_apply_governance),
        ("11.4 Hedge Fund Setup", example_11_4_quick_hedge_fund_setup),
    ]
    
    passed = 0
    failed = 0
    
    for name, func in examples:
        print(f"\n--- {name} ---")
        try:
            func()
            passed += 1
        except Exception as e:
            print(f"  ❌ Failed: {e}")
            failed += 1
    
    print("\n" + "="*70)
    print(f"Results: {passed} passed, {failed} failed")
    print("="*70)
    print("\nView all datasets at: http://localhost:9002")


if __name__ == "__main__":
    run_all_examples()
