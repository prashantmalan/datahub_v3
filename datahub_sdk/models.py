"""
Data models for DataHub SDK.

Provides type hints and data classes for clean developer experience.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum


class OwnershipType(str, Enum):
    """Types of dataset ownership."""
    TECHNICAL_OWNER = "TECHNICAL_OWNER"
    BUSINESS_OWNER = "BUSINESS_OWNER"
    DATA_STEWARD = "DATA_STEWARD"
    PRODUCER = "PRODUCER"
    CONSUMER = "CONSUMER"
    DEVELOPER = "DEVELOPER"


class OperationType(str, Enum):
    """Types of data operations."""
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    CREATE = "CREATE"
    ALTER = "ALTER"
    DROP = "DROP"
    CUSTOM = "CUSTOM"


@dataclass
class OwnerInfo:
    """
    Represents an owner of a dataset.
    
    Attributes:
        id: Owner identifier (username or group name)
        type: "USER" or "GROUP"
        ownership_type: Type of ownership (TECHNICAL_OWNER, BUSINESS_OWNER, etc.)
    
    Example:
        >>> owner = OwnerInfo("data-engineering", "GROUP", OwnershipType.TECHNICAL_OWNER)
    """
    id: str
    type: str = "GROUP"  # "USER" or "GROUP"
    ownership_type: OwnershipType = OwnershipType.TECHNICAL_OWNER
    
    def to_dict(self) -> Dict[str, str]:
        return {
            "id": self.id,
            "type": self.type,
            "ownership_type": self.ownership_type.value if isinstance(self.ownership_type, OwnershipType) else self.ownership_type,
        }


@dataclass
class DatasetInfo:
    """
    Metadata about a dataset for registration.
    
    Attributes:
        name: Dataset name/path (e.g., "data/raw/positions.csv")
        description: Human-readable description
        tags: List of tag names to apply
        owners: List of OwnerInfo objects
        domain: Domain to assign (e.g., "investment", "risk")
        custom_properties: Additional key-value properties
    
    Example:
        >>> info = DatasetInfo(
        ...     name="data/processed/daily_pnl.csv",
        ...     description="Daily P&L by fund and strategy",
        ...     tags=["derived", "performance"],
        ...     owners=[OwnerInfo("data-engineering", "GROUP")],
        ...     domain="investment",
        ... )
    """
    name: str
    description: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    owners: List[OwnerInfo] = field(default_factory=list)
    domain: Optional[str] = None
    custom_properties: Dict[str, str] = field(default_factory=dict)


@dataclass
class LineageInfo:
    """
    Represents data lineage (transformation flow).
    
    Attributes:
        sources: List of source dataset names
        target: Target dataset name
        transformation: Description of the transformation
    
    Example:
        >>> lineage = LineageInfo(
        ...     sources=["positions.csv", "securities.csv"],
        ...     target="enriched_positions.csv",
        ...     transformation="JOIN on security_id + P&L calculation",
        ... )
    """
    sources: List[str]
    target: str
    transformation: Optional[str] = None


@dataclass
class AssertionResult:
    """
    Result of a data quality assertion.
    
    Attributes:
        id: Unique assertion identifier
        dataset: Dataset being validated
        name: Human-readable assertion name
        passed: Whether the assertion passed
        message: Detailed result message
    
    Example:
        >>> result = AssertionResult(
        ...     id="check_null_security_id",
        ...     dataset="positions.csv",
        ...     name="No null security IDs",
        ...     passed=True,
        ...     message="Found 0 null values",
        ... )
    """
    id: str
    dataset: str
    name: str
    passed: bool
    message: Optional[str] = None


@dataclass
class PipelineRunInfo:
    """
    Information about a pipeline run.
    
    Attributes:
        run_id: Unique run identifier
        pipeline_name: Name of the pipeline
        started_at: When the run started
        completed_at: When the run completed (if finished)
        status: Current status (running, completed, failed)
        steps_completed: Number of steps completed
    """
    run_id: str
    pipeline_name: str
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    status: str = "running"
    steps_completed: int = 0
    custom_properties: Dict[str, str] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "pipeline_name": self.pipeline_name,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "status": self.status,
            "steps_completed": self.steps_completed,
            **self.custom_properties,
        }


@dataclass  
class DomainInfo:
    """
    Domain definition for organizing datasets.
    
    Attributes:
        id: Unique domain identifier
        name: Display name
        description: Domain description
    
    Example:
        >>> domain = DomainInfo("risk", "Risk Management", "Risk analytics and monitoring data")
    """
    id: str
    name: str
    description: Optional[str] = None


@dataclass
class GlossaryTermInfo:
    """
    Business glossary term definition.
    
    Attributes:
        id: Unique term identifier
        name: Display name
        definition: Term definition
        group: Parent glossary group/category
    
    Example:
        >>> term = GlossaryTermInfo(
        ...     id="nav",
        ...     name="Net Asset Value (NAV)",
        ...     definition="Total value of fund assets minus liabilities",
        ...     group="portfolio_terms",
        ... )
    """
    id: str
    name: str
    definition: str
    group: Optional[str] = None
