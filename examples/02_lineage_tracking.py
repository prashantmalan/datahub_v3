"""
Example 2: Lineage Tracking

This example shows how to emit data lineage when creating
derived datasets from source datasets.
"""
import pandas as pd
from datahub_sdk import DataHubClient


def manual_lineage():
    """Manually emit lineage after transformation."""
    
    client = DataHubClient()
    
    # Load source data
    positions = pd.read_csv("data/raw/positions.csv")
    securities = pd.read_csv("data/raw/securities.csv")
    
    # Register source datasets
    client.register_dataset("data/raw/positions.csv", positions)
    client.register_dataset("data/raw/securities.csv", securities)
    
    # Transform: join and calculate
    enriched = positions.merge(securities, on="security_id")
    enriched["market_value"] = enriched["quantity"] * enriched["price"]
    
    # Register derived dataset
    client.register_dataset(
        name="data/processed/enriched_positions.csv",
        df=enriched,
        description="Positions enriched with security details and market values",
        tags=["derived", "eod"],
    )
    
    # Emit lineage: sources -> target
    client.emit_lineage(
        sources=["data/raw/positions.csv", "data/raw/securities.csv"],
        target="data/processed/enriched_positions.csv",
        transformation="JOIN on security_id + market value calculation",
    )


def multi_level_lineage():
    """Create multi-level lineage (A -> B -> C)."""
    
    client = DataHubClient()
    
    # Level 1: Raw data
    raw_df = pd.DataFrame({"id": [1, 2], "value": [100, 200]})
    client.register_dataset("data/raw/input.csv", raw_df)
    
    # Level 2: Cleaned data
    clean_df = raw_df.copy()
    clean_df["value"] = clean_df["value"].fillna(0)
    client.register_dataset("data/staging/clean.csv", clean_df, tags=["staging"])
    client.emit_lineage(
        sources=["data/raw/input.csv"],
        target="data/staging/clean.csv",
    )
    
    # Level 3: Aggregated data
    agg_df = clean_df.groupby("id").sum().reset_index()
    client.register_dataset("data/processed/aggregated.csv", agg_df, tags=["derived"])
    client.emit_lineage(
        sources=["data/staging/clean.csv"],
        target="data/processed/aggregated.csv",
    )
    
    # In DataHub, you'll see: raw -> staging -> processed


if __name__ == "__main__":
    manual_lineage()
    multi_level_lineage()
    print("Lineage examples completed!")
