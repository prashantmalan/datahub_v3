"""
Example 4: Using Context Managers

Context managers provide structured pipeline tracking with
automatic cleanup and error handling.
"""
import pandas as pd
from pathlib import Path
from datahub_sdk import PipelineContext, DataHubClient
from datahub_sdk.context import StepContext


# ============================================================================
# Example 1: Basic PipelineContext usage
# ============================================================================

def basic_context_usage():
    """Use PipelineContext for automatic run tracking."""
    
    with PipelineContext("daily_etl") as ctx:
        # Load data using context helper (auto-registers)
        positions_df = ctx.load_dataset(
            "data/raw/positions.csv",
            description="Raw position data from portfolio system",
        )
        
        securities_df = ctx.load_dataset(
            "data/raw/securities.csv",
            description="Security master data",
        )
        
        # Transform
        enriched = positions_df.merge(securities_df, on="security_id")
        enriched["market_value"] = enriched["quantity"] * enriched["price"]
        
        # Save and register with lineage
        ctx.save_dataset(
            df=enriched,
            path="data/processed/enriched_positions.csv",
            sources=["data/raw/positions.csv", "data/raw/securities.csv"],
            description="Positions with security details and market values",
            tags=["derived", "eod"],
            domain="investment",
        )
        
        # Run data quality check
        null_count = enriched["security_id"].isna().sum()
        ctx.emit_assertion(
            assertion_id="no_null_securities",
            dataset="data/processed/enriched_positions.csv",
            passed=(null_count == 0),
            message=f"Found {null_count} null security IDs",
        )
    
    # Run ID is available after context exits
    print(f"Completed run: {ctx.run_id}")


# ============================================================================
# Example 2: Using StepContext for granular tracking
# ============================================================================

def step_context_usage():
    """Use StepContext for tracking individual pipeline steps."""
    
    with PipelineContext("etl_with_steps") as pipeline:
        
        # Step 1: Load
        with StepContext(pipeline, "load_data") as step:
            positions = pd.read_csv("data/raw/positions.csv")
            securities = pd.read_csv("data/raw/securities.csv")
            market_data = pd.read_csv("data/raw/market_data.csv")
            
            step.register_dataset("data/raw/positions.csv", positions)
            step.register_dataset("data/raw/securities.csv", securities)
            step.register_dataset("data/raw/market_data.csv", market_data)
        
        # Step 2: Enrich
        with StepContext(pipeline, "enrich_positions") as step:
            enriched = positions.merge(securities, on="security_id")
            enriched = enriched.merge(
                market_data.groupby("security_id").last(), 
                on="security_id",
            )
            
            step.register_dataset(
                "data/processed/enriched_positions.csv",
                enriched,
                sources=[
                    "data/raw/positions.csv",
                    "data/raw/securities.csv",
                    "data/raw/market_data.csv",
                ],
            )
        
        # Step 3: Aggregate
        with StepContext(pipeline, "aggregate_pnl") as step:
            daily_pnl = enriched.groupby(["fund_id", "asset_class"]).agg({
                "market_value": "sum",
            }).reset_index()
            
            step.register_dataset(
                "data/processed/daily_pnl.csv",
                daily_pnl,
                sources=["data/processed/enriched_positions.csv"],
            )


# ============================================================================
# Example 3: Error handling with context managers
# ============================================================================

def error_handling_example():
    """Context managers handle errors gracefully."""
    
    try:
        with PipelineContext("risky_pipeline") as ctx:
            # This will fail, but context cleanup still happens
            df = pd.read_csv("nonexistent_file.csv")
            
    except FileNotFoundError:
        print(f"Pipeline failed but cleanup was done")
        print(f"Run ID was: {ctx.run_id}")


# ============================================================================
# Example 4: Dry-run mode (no DataHub emission)
# ============================================================================

def dry_run_example():
    """Run pipeline without emitting to DataHub."""
    
    # Set emit_to_datahub=False for testing
    with PipelineContext("test_pipeline", emit_to_datahub=False) as ctx:
        df = pd.DataFrame({"a": [1, 2, 3]})
        
        # These calls are no-ops when emit_to_datahub=False
        ctx.save_dataset(df, "test.csv")
    
    print("Dry run completed - no data sent to DataHub")


if __name__ == "__main__":
    basic_context_usage()
    step_context_usage()
    dry_run_example()
    print("Context manager examples completed!")
