"""
Decorators for easy DataHub integration in pipelines.

These decorators allow developers to add DataHub tracking
with minimal code changes to existing pipelines.
"""
import functools
from typing import List, Callable, Optional, Any
from datetime import datetime

from datahub_sdk.client import DataHubClient


# Global client instance for decorators
_global_client: Optional[DataHubClient] = None


def get_client() -> DataHubClient:
    """Get or create the global DataHub client."""
    global _global_client
    if _global_client is None:
        _global_client = DataHubClient()
    return _global_client


def set_client(client: DataHubClient) -> None:
    """Set a custom global client for decorators."""
    global _global_client
    _global_client = client


def track_pipeline(
    name: str = None,
    emit_to_datahub: bool = True,
):
    """
    Decorator to track an entire pipeline run.
    
    Automatically starts and ends a tracked run, handling errors gracefully.
    
    Args:
        name: Pipeline name for tracking (default: function name)
        emit_to_datahub: Whether to emit to DataHub (set False for testing)
    
    Example:
        >>> @track_pipeline("daily_etl")
        ... def run_daily_etl():
        ...     # Load data
        ...     df = pd.read_csv("input.csv")
        ...     # Transform
        ...     result = transform(df)
        ...     # Save
        ...     result.to_csv("output.csv")
        ...     return result
        >>> 
        >>> # Run the pipeline - automatically tracked!
        >>> run_daily_etl()
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not emit_to_datahub:
                return func(*args, **kwargs)
            
            client = get_client()
            pipeline_name = name or func.__name__
            
            try:
                run_id = client.start_run(pipeline_name)
                result = func(*args, **kwargs)
                client.end_run()
                return result
            except Exception as e:
                print(f"[DataHub SDK] Pipeline {pipeline_name} failed: {e}")
                client.end_run()
                raise
        
        return wrapper
    return decorator


def track_step(
    name: str = None,
    sources: List[str] = None,
    target: str = None,
    tags: List[str] = None,
):
    """
    Decorator to track a pipeline step with lineage.
    
    Use this on functions that transform data to automatically
    emit lineage when the step completes.
    
    Args:
        name: Step name (default: function name)
        sources: Source dataset names for lineage
        target: Target dataset name for lineage
        tags: Tags to apply to target dataset
    
    Example:
        >>> @track_step(
        ...     sources=["positions.csv", "securities.csv"],
        ...     target="enriched_positions.csv",
        ...     tags=["derived", "eod"],
        ... )
        ... def enrich_positions(positions_df, securities_df):
        ...     return positions_df.merge(securities_df, on="security_id")
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            client = get_client()
            step_name = name or func.__name__
            
            start_time = datetime.now()
            
            try:
                result = func(*args, **kwargs)
                
                # Emit lineage if configured
                if sources and target:
                    client.emit_lineage(sources, target)
                
                # Apply tags if configured
                if target and tags:
                    client.apply_tags(target, tags)
                
                elapsed = (datetime.now() - start_time).total_seconds()
                print(f"[DataHub SDK] Step {step_name} completed in {elapsed:.2f}s")
                
                return result
                
            except Exception as e:
                print(f"[DataHub SDK] Step {step_name} failed: {e}")
                raise
        
        return wrapper
    return decorator


def emit_dataset(
    name: str = None,
    description: str = None,
    tags: List[str] = None,
    domain: str = None,
):
    """
    Decorator to emit dataset metadata after a function returns a DataFrame.
    
    The decorated function should return a pandas DataFrame.
    Schema is automatically inferred from the returned DataFrame.
    
    Args:
        name: Dataset name (required if not inferrable)
        description: Dataset description
        tags: Tags to apply
        domain: Domain to assign
    
    Example:
        >>> @emit_dataset(
        ...     name="data/processed/daily_pnl.csv",
        ...     description="Daily P&L aggregated by fund",
        ...     tags=["performance", "derived"],
        ...     domain="investment",
        ... )
        ... def calculate_daily_pnl(enriched_df):
        ...     return enriched_df.groupby("fund_id").agg({"pnl": "sum"})
        >>> 
        >>> result = calculate_daily_pnl(df)  # Automatically registered!
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            
            client = get_client()
            
            # Use provided name or try to infer from function name
            dataset_name = name or f"{func.__name__}.csv"
            
            # Register dataset with the result DataFrame
            import pandas as pd
            if isinstance(result, pd.DataFrame):
                client.register_dataset(
                    name=dataset_name,
                    df=result,
                    description=description,
                    tags=tags,
                    domain=domain,
                    custom_properties={
                        "row_count": str(len(result)),
                        "column_count": str(len(result.columns)),
                        "created_by": func.__name__,
                    },
                )
            
            return result
        
        return wrapper
    return decorator


def emit_lineage(
    sources: List[str],
    target: str,
    transformation: str = None,
):
    """
    Decorator to emit lineage after a transformation function.
    
    Args:
        sources: Source dataset names
        target: Target dataset name
        transformation: Description of transformation
    
    Example:
        >>> @emit_lineage(
        ...     sources=["trades.csv", "counterparties.csv"],
        ...     target="trade_analytics.csv",
        ...     transformation="Aggregate trade metrics by venue and counterparty",
        ... )
        ... def create_trade_analytics(trades_df, counterparties_df):
        ...     return trades_df.merge(counterparties_df).groupby(...).agg(...)
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            
            client = get_client()
            client.emit_lineage(sources, target, transformation)
            
            return result
        
        return wrapper
    return decorator


def with_assertion(
    assertion_id: str,
    dataset: str,
    check: Callable[[Any], bool],
    message_fn: Callable[[Any], str] = None,
):
    """
    Decorator to run a data quality assertion after a function.
    
    Args:
        assertion_id: Unique assertion identifier
        dataset: Dataset being validated
        check: Function that takes the result and returns True/False
        message_fn: Function that takes the result and returns a message
    
    Example:
        >>> @with_assertion(
        ...     assertion_id="no_negative_notional",
        ...     dataset="trades.csv",
        ...     check=lambda df: (df["notional"] >= 0).all(),
        ...     message_fn=lambda df: f"Found {(df['notional'] < 0).sum()} negative values",
        ... )
        ... def load_trades():
        ...     return pd.read_csv("trades.csv")
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            
            client = get_client()
            passed = check(result)
            message = message_fn(result) if message_fn else None
            
            client.emit_assertion(assertion_id, dataset, passed, message)
            
            return result
        
        return wrapper
    return decorator
