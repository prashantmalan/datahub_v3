"""
Example 5: Quick Start - Complete ETL Pipeline

This example shows a complete ETL pipeline using the DataHub SDK.
Copy this pattern for your own pipelines.
"""
import pandas as pd
from pathlib import Path
from datahub_sdk import DataHubClient, PipelineContext, track_pipeline
from datahub_sdk.models import OwnerInfo, OwnershipType


# ============================================================================
# Pattern 1: Simple Script (recommended for most use cases)
# ============================================================================

def simple_etl():
    """
    Simple ETL script pattern.
    Good for: standalone scripts, notebooks, simple pipelines.
    """
    client = DataHubClient()
    run_id = client.start_run("simple_etl")
    
    try:
        # 1. Load and register source data
        positions = pd.read_csv("data/raw/positions.csv")
        client.register_dataset("data/raw/positions.csv", positions,
                               description="Raw position data")
        
        securities = pd.read_csv("data/raw/securities.csv")
        client.register_dataset("data/raw/securities.csv", securities,
                               description="Security master")
        
        # 2. Transform
        enriched = positions.merge(securities, on="security_id")
        enriched["market_value"] = enriched["quantity"] * enriched["price"]
        
        # 3. Save and register output with lineage
        enriched.to_csv("data/processed/enriched.csv", index=False)
        
        client.register_dataset(
            name="data/processed/enriched.csv",
            df=enriched,
            description="Enriched positions with market values",
            tags=["derived", "eod"],
            domain="investment",
        )
        
        client.emit_lineage(
            sources=["data/raw/positions.csv", "data/raw/securities.csv"],
            target="data/processed/enriched.csv",
        )
        
        client.record_operation("data/processed/enriched.csv", rows_affected=len(enriched))
        
        # 4. Data quality check
        null_count = enriched["market_value"].isna().sum()
        client.emit_assertion(
            assertion_id="no_null_market_values",
            dataset="data/processed/enriched.csv",
            passed=(null_count == 0),
            message=f"Null values: {null_count}",
        )
        
    finally:
        client.end_run()
    
    print(f"Completed: {run_id}")


# ============================================================================
# Pattern 2: Context Manager (recommended for structured pipelines)
# ============================================================================

def structured_etl():
    """
    Structured ETL using context managers.
    Good for: multi-step pipelines, error handling, team standards.
    """
    with PipelineContext("structured_etl") as ctx:
        # Step 1: Load
        positions = ctx.load_dataset("data/raw/positions.csv")
        securities = ctx.load_dataset("data/raw/securities.csv")
        
        # Step 2: Transform
        enriched = positions.merge(securities, on="security_id")
        enriched["market_value"] = enriched["quantity"] * enriched["price"]
        
        # Step 3: Save with automatic lineage
        ctx.save_dataset(
            df=enriched,
            path="data/processed/enriched.csv",
            sources=["data/raw/positions.csv", "data/raw/securities.csv"],
            tags=["derived"],
            domain="investment",
        )
        
        # Step 4: Aggregate
        summary = enriched.groupby("fund_id")["market_value"].sum().reset_index()
        
        ctx.save_dataset(
            df=summary,
            path="data/processed/fund_summary.csv",
            sources=["data/processed/enriched.csv"],
            description="Market value by fund",
        )


# ============================================================================
# Pattern 3: Decorator (recommended for function-based pipelines)
# ============================================================================

@track_pipeline("decorated_etl")
def decorated_etl():
    """
    Decorated ETL function.
    Good for: Airflow tasks, reusable functions, minimal boilerplate.
    """
    from datahub_sdk.decorators import get_client
    client = get_client()
    
    # Load
    positions = pd.read_csv("data/raw/positions.csv")
    securities = pd.read_csv("data/raw/securities.csv")
    
    client.register_dataset("data/raw/positions.csv", positions)
    client.register_dataset("data/raw/securities.csv", securities)
    
    # Transform
    enriched = positions.merge(securities, on="security_id")
    enriched.to_csv("data/processed/enriched.csv", index=False)
    
    client.register_dataset("data/processed/enriched.csv", enriched)
    client.emit_lineage(
        ["data/raw/positions.csv", "data/raw/securities.csv"],
        "data/processed/enriched.csv",
    )
    
    return enriched


# ============================================================================
# Pattern 4: Class-based Pipeline (recommended for complex pipelines)
# ============================================================================

class ETLPipeline:
    """
    Class-based ETL pattern.
    Good for: complex logic, dependency injection, testing.
    """
    
    def __init__(self, emit_to_datahub: bool = True):
        self.emit = emit_to_datahub
        self.client = DataHubClient() if emit_to_datahub else None
        self.run_id = None
    
    def run(self):
        """Run the complete ETL pipeline."""
        if self.emit:
            self.run_id = self.client.start_run("class_based_etl")
        
        try:
            self._load()
            self._transform()
            self._validate()
            self._save()
        finally:
            if self.emit:
                self.client.end_run()
    
    def _load(self):
        self.positions = pd.read_csv("data/raw/positions.csv")
        self.securities = pd.read_csv("data/raw/securities.csv")
        
        if self.emit:
            self.client.register_dataset("data/raw/positions.csv", self.positions)
            self.client.register_dataset("data/raw/securities.csv", self.securities)
    
    def _transform(self):
        self.enriched = self.positions.merge(self.securities, on="security_id")
        self.enriched["market_value"] = self.enriched["quantity"] * self.enriched["price"]
    
    def _validate(self):
        if self.emit:
            null_count = self.enriched["market_value"].isna().sum()
            self.client.emit_assertion(
                "no_null_market_values",
                "data/processed/enriched.csv",
                null_count == 0,
            )
    
    def _save(self):
        self.enriched.to_csv("data/processed/enriched.csv", index=False)
        
        if self.emit:
            self.client.register_dataset("data/processed/enriched.csv", self.enriched)
            self.client.emit_lineage(
                ["data/raw/positions.csv", "data/raw/securities.csv"],
                "data/processed/enriched.csv",
            )


if __name__ == "__main__":
    # Run any pattern
    simple_etl()
    # structured_etl()
    # decorated_etl()
    # ETLPipeline().run()
    print("Quick start examples completed!")
