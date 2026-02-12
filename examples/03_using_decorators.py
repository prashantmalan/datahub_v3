"""
Example 3: Using Decorators

Decorators provide the cleanest way to add DataHub tracking
to existing pipelines with minimal code changes.
"""
import pandas as pd
from datahub_sdk import track_pipeline, track_step, emit_dataset, emit_lineage


# ============================================================================
# Example 1: Track entire pipeline with @track_pipeline
# ============================================================================

@track_pipeline("daily_positions_etl")
def run_positions_pipeline():
    """
    This pipeline is automatically tracked.
    A unique run_id is generated when it starts.
    """
    # Load
    positions = pd.read_csv("data/raw/positions.csv")
    securities = pd.read_csv("data/raw/securities.csv")
    
    # Transform
    enriched = positions.merge(securities, on="security_id")
    
    # Save
    enriched.to_csv("data/processed/enriched_positions.csv", index=False)
    
    return enriched


# ============================================================================
# Example 2: Track individual steps with @track_step
# ============================================================================

@track_step(
    sources=["data/raw/positions.csv", "data/raw/securities.csv"],
    target="data/processed/enriched_positions.csv",
    tags=["derived", "portfolio-analytics"],
)
def enrich_positions(positions_df: pd.DataFrame, securities_df: pd.DataFrame):
    """
    Lineage is automatically emitted when this function completes.
    """
    enriched = positions_df.merge(securities_df, on="security_id")
    enriched["market_value"] = enriched["quantity"] * enriched["price"]
    return enriched


# ============================================================================
# Example 3: Auto-register returned DataFrame with @emit_dataset
# ============================================================================

@emit_dataset(
    name="data/processed/daily_pnl.csv",
    description="Daily P&L aggregated by fund and strategy",
    tags=["derived", "performance", "management-reporting"],
    domain="investment",
)
def calculate_daily_pnl(enriched_df: pd.DataFrame) -> pd.DataFrame:
    """
    The returned DataFrame is automatically registered with DataHub.
    Schema is inferred from the DataFrame columns.
    """
    daily_pnl = enriched_df.groupby(["fund_id", "strategy"]).agg({
        "market_value": "sum",
        "pnl": "sum",
    }).reset_index()
    
    return daily_pnl


# ============================================================================
# Example 4: Emit lineage with @emit_lineage
# ============================================================================

@emit_lineage(
    sources=["data/raw/trades.csv", "data/raw/counterparties.csv"],
    target="data/processed/trade_analytics.csv",
    transformation="Aggregate by venue and counterparty, calculate commission bps",
)
def create_trade_analytics(trades_df: pd.DataFrame, counterparties_df: pd.DataFrame):
    """
    Lineage is automatically emitted after the function completes.
    """
    merged = trades_df.merge(counterparties_df, on="counterparty_id")
    
    analytics = merged.groupby(["venue", "counterparty_name"]).agg({
        "notional": "sum",
        "commission": "sum",
        "trade_id": "count",
    }).reset_index()
    
    analytics["commission_bps"] = (analytics["commission"] / analytics["notional"]) * 10000
    
    return analytics


# ============================================================================
# Example 5: Combine decorators for full tracking
# ============================================================================

@track_pipeline("complete_etl")
def run_complete_pipeline():
    """Complete pipeline with nested decorated functions."""
    
    # Load (tracked automatically due to @track_pipeline)
    positions = pd.read_csv("data/raw/positions.csv")
    securities = pd.read_csv("data/raw/securities.csv")
    
    # Transform with lineage
    enriched = enrich_positions(positions, securities)
    enriched.to_csv("data/processed/enriched_positions.csv", index=False)
    
    # Aggregate with auto-registration
    daily_pnl = calculate_daily_pnl(enriched)
    daily_pnl.to_csv("data/processed/daily_pnl.csv", index=False)
    
    return daily_pnl


if __name__ == "__main__":
    # Run any of the decorated functions
    run_positions_pipeline()
    run_complete_pipeline()
    print("Decorator examples completed!")
