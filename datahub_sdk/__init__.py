"""
DataHub SDK for Hedge Fund Data Platform.

A developer-friendly framework for pushing metadata to DataHub.

Quick Start:
    from datahub_sdk import DataHubClient, track_pipeline, emit_dataset
    
    # Option 1: Use the client directly
    client = DataHubClient()
    client.register_dataset("my_data.csv", df, description="My dataset")
    
    # Option 2: Use decorators for automatic tracking
    @track_pipeline("my_pipeline")
    def my_etl():
        # Your ETL logic here
        pass
    
    # Option 3: Use context managers
    with DataHubClient() as client:
        client.register_dataset(...)

Features:
    - Automatic schema inference from pandas DataFrames
    - Pipeline lineage tracking with decorators
    - Data quality assertion emission
    - Governance (domains, tags, ownership, glossary)
    - Run history tracking with unique run IDs

For detailed documentation, see README.md
"""

# Core client
from datahub_sdk.client import DataHubClient

# Decorators for easy pipeline integration
from datahub_sdk.decorators import (
    track_pipeline,
    track_step,
    emit_dataset,
    emit_lineage,
)

# Context managers
from datahub_sdk.context import PipelineContext

# Governance utilities
from datahub_sdk.governance import GovernanceManager

# Data Quality (BCBS 239)
from datahub_sdk.data_quality import (
    DataQualityChecker,
    DQDimension,
    DQResult,
    DQReport,
    Severity,
    run_dq_checks,
)

# Dataset Profiling (for Stats tab)
from datahub_sdk.profiling import (
    DatasetProfiler,
    DatasetProfile,
    ColumnProfile,
    profile_dataset,
)

# Audit Logging
from datahub_sdk.audit import (
    AuditLogger,
    AuditAction,
    AuditEntry,
    get_audit_logger,
    audit_log,
)

# Configuration Loading
from datahub_sdk.config_loader import (
    ConfigLoader,
    DatasetConfig,
    load_config,
    get_config,
)

# Models for type hints
from datahub_sdk.models import (
    DatasetInfo,
    LineageInfo,
    OwnerInfo,
    OwnershipType,
    OperationType,
    AssertionResult,
    PipelineRunInfo,
    DomainInfo,
    GlossaryTermInfo,
)

# Version
__version__ = "1.1.0"

# Public API
__all__ = [
    # Core
    "DataHubClient",
    # Decorators
    "track_pipeline",
    "track_step", 
    "emit_dataset",
    "emit_lineage",
    # Context
    "PipelineContext",
    # Governance
    "GovernanceManager",
    # Data Quality
    "DataQualityChecker",
    "DQDimension",
    "DQResult",
    "DQReport",
    "Severity",
    "run_dq_checks",
    # Profiling
    "DatasetProfiler",
    "DatasetProfile",
    "ColumnProfile",
    "profile_dataset",
    # Audit
    "AuditLogger",
    "AuditAction",
    "AuditEntry",
    "get_audit_logger",
    "audit_log",
    # Config
    "ConfigLoader",
    "DatasetConfig",
    "load_config",
    "get_config",
    # Models
    "DatasetInfo",
    "LineageInfo",
    "OwnerInfo",
    "OwnershipType",
    "OperationType",
    "AssertionResult",
    "PipelineRunInfo",
    "DomainInfo",
    "GlossaryTermInfo",
]
