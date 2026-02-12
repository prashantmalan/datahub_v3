"""
Example 1: Basic Dataset Registration

This example shows how to register a dataset with the DataHub SDK.
This is the simplest way to add a dataset to the metadata catalog.
"""
import pandas as pd
from datahub_sdk import DataHubClient


def basic_registration():
    """Register a simple dataset."""
    
    # Create client
    client = DataHubClient()
    
    # Create sample data
    df = pd.DataFrame({
        "security_id": ["SEC001", "SEC002", "SEC003"],
        "name": ["Apple Inc", "Microsoft Corp", "Google Inc"],
        "price": [150.0, 380.0, 140.0],
    })
    
    # Register dataset - schema is inferred automatically
    client.register_dataset(
        name="data/raw/securities.csv",
        df=df,
        description="Security master data",
    )


def registration_with_metadata():
    """Register with tags, ownership, and domain."""
    
    client = DataHubClient()
    
    df = pd.DataFrame({
        "position_id": [1, 2, 3],
        "security_id": ["SEC001", "SEC002", "SEC003"],
        "quantity": [1000, 500, 750],
        "market_value": [150000, 190000, 105000],
    })
    
    # Full registration with all metadata
    client.register_dataset(
        name="data/raw/positions.csv",
        df=df,
        description="Current portfolio positions by fund and strategy",
        tags=["position-data", "book-of-record", "eod"],
        owners=[
            {"id": "data-engineering", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
            {"id": "portfolio-management", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
        ],
        domain="investment",
        custom_properties={
            "refresh_frequency": "daily",
            "source_system": "Portfolio Management System",
            "data_classification": "internal",
        },
    )


def context_manager_usage():
    """Use context manager for automatic cleanup."""
    
    with DataHubClient() as client:
        df = pd.read_csv("data/raw/trades.csv")
        
        client.register_dataset(
            name="data/raw/trades.csv",
            df=df,
            description="Trade execution history",
        )
        
        # Client is automatically cleaned up when exiting the context


if __name__ == "__main__":
    # Run examples (DataHub must be running)
    basic_registration()
    registration_with_metadata()
    context_manager_usage()
    print("Examples completed!")
