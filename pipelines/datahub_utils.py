"""
DataHub utility functions for metadata emission.

This module provides helper functions to interact with DataHub:
- Register datasets with schema
- Emit lineage between datasets
- Apply tags, glossary terms, and ownership
- Push data quality assertion results

Usage:
    from pipelines.datahub_utils import DataHubEmitter
    
    emitter = DataHubEmitter()
    emitter.emit_dataset("customers.csv", schema_fields=[...])
    emitter.emit_lineage(sources=["customers.csv"], target="enriched.csv")
"""
import sys
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime
import pandas as pd

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import DATAHUB_GMS_URL, PLATFORM, PLATFORM_INSTANCE, ENV, PROJECT_ROOT

# DataHub imports
from datahub.emitter.rest_emitter import DatahubRestEmitter
from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.metadata.schema_classes import (
    # Dataset metadata
    DatasetPropertiesClass,
    SchemaMetadataClass,
    SchemaFieldClass,
    SchemaFieldDataTypeClass,
    StringTypeClass,
    NumberTypeClass,
    BooleanTypeClass,
    DateTypeClass,
    OtherSchemaClass,
    # Lineage
    UpstreamClass,
    UpstreamLineageClass,
    DatasetLineageTypeClass,
    # Tags
    GlobalTagsClass,
    TagAssociationClass,
    TagPropertiesClass,
    # Glossary
    GlossaryTermsClass,
    GlossaryTermAssociationClass,
    # Ownership
    OwnershipClass,
    OwnerClass,
    OwnershipTypeClass,
    # Domain
    DomainsClass,
    DomainPropertiesClass,
    # Data quality / Assertions
    AssertionInfoClass,
    AssertionTypeClass,
    DatasetAssertionInfoClass,
    DatasetAssertionScopeClass,
    AssertionStdOperatorClass,
    AssertionResultClass,
    AssertionResultTypeClass,
    AssertionRunEventClass,
    AssertionRunStatusClass,
    # Operations
    OperationClass,
    OperationTypeClass,
)
from datahub.metadata.urns import (
    DatasetUrn,
    TagUrn,
    GlossaryTermUrn,
    CorpUserUrn,
    CorpGroupUrn,
    DomainUrn,
    AssertionUrn,
)

import uuid

# Global run tracking
class PipelineRun:
    """Track pipeline execution for consistent run IDs across operations."""
    _current_run_id: str = None
    _run_history: list = []
    
    @classmethod
    def start_new_run(cls, run_name: str = None) -> str:
        """Start a new pipeline run and return the run ID."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        cls._current_run_id = f"{run_name or 'pipeline'}_{timestamp}_{uuid.uuid4().hex[:6]}"
        cls._run_history.append({
            "run_id": cls._current_run_id,
            "started_at": datetime.now().isoformat(),
        })
        return cls._current_run_id
    
    @classmethod
    def get_current_run_id(cls) -> str:
        """Get the current run ID, creating one if needed."""
        if cls._current_run_id is None:
            cls.start_new_run()
        return cls._current_run_id
    
    @classmethod
    def get_run_count(cls) -> int:
        """Get total number of runs in this session."""
        return len(cls._run_history)


# Pandas dtype to DataHub type mapping
DTYPE_MAPPING = {
    "int64": NumberTypeClass,
    "int32": NumberTypeClass,
    "float64": NumberTypeClass,
    "float32": NumberTypeClass,
    "object": StringTypeClass,
    "string": StringTypeClass,
    "bool": BooleanTypeClass,
    "boolean": BooleanTypeClass,
    "datetime64[ns]": DateTypeClass,
    "datetime64": DateTypeClass,
}


class DataHubEmitter:
    """
    Helper class for emitting metadata to DataHub.
    
    Provides high-level methods for common metadata operations.
    """
    
    def __init__(self, gms_url: str = DATAHUB_GMS_URL):
        """Initialize the DataHub emitter."""
        self.gms_url = gms_url
        self.emitter = DatahubRestEmitter(gms_server=gms_url)
        self.platform = PLATFORM
        self.platform_instance = PLATFORM_INSTANCE
        self.env = ENV
    
    def test_connection(self) -> bool:
        """Test connection to DataHub GMS."""
        try:
            self.emitter.test_connection()
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False
    
    def _make_dataset_urn(self, dataset_name: str) -> str:
        """Create a dataset URN from a name."""
        return str(DatasetUrn(
            platform=self.platform,
            name=dataset_name,
            env=self.env,
        ))
    
    def _infer_schema_from_dataframe(self, df: pd.DataFrame) -> List[SchemaFieldClass]:
        """Infer schema fields from a pandas DataFrame."""
        fields = []
        
        for col_name, dtype in df.dtypes.items():
            dtype_str = str(dtype)
            type_class = DTYPE_MAPPING.get(dtype_str, StringTypeClass)
            
            fields.append(SchemaFieldClass(
                fieldPath=col_name,
                type=SchemaFieldDataTypeClass(type=type_class()),
                nativeDataType=dtype_str,
                description=f"Column: {col_name}",
            ))
        
        return fields
    
    def emit_dataset(
        self,
        dataset_name: str,
        df: pd.DataFrame = None,
        schema_fields: List[SchemaFieldClass] = None,
        description: str = None,
        custom_properties: Dict[str, str] = None,
    ) -> str:
        """
        Register a dataset with DataHub, including schema.
        
        Args:
            dataset_name: Name of the dataset (e.g., "raw/customers.csv")
            df: Optional DataFrame to infer schema from
            schema_fields: Optional explicit schema fields
            description: Dataset description
            custom_properties: Additional properties dict
            
        Returns:
            The dataset URN
        """
        dataset_urn = self._make_dataset_urn(dataset_name)
        
        # Infer schema from DataFrame if provided
        if df is not None and schema_fields is None:
            schema_fields = self._infer_schema_from_dataframe(df)
        
        # Dataset properties
        properties = DatasetPropertiesClass(
            name=dataset_name,
            description=description or f"Dataset: {dataset_name}",
            customProperties=custom_properties or {},
        )
        
        self.emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=properties,
        ))
        
        # Schema metadata
        if schema_fields:
            schema = SchemaMetadataClass(
                schemaName=dataset_name,
                platform=f"urn:li:dataPlatform:{self.platform}",
                version=0,
                hash="",
                platformSchema=OtherSchemaClass(rawSchema=""),
                fields=schema_fields,
            )
            
            self.emitter.emit(MetadataChangeProposalWrapper(
                entityUrn=dataset_urn,
                aspect=schema,
            ))
        
        print(f"[DataHub] Emitted dataset: {dataset_name}")
        return dataset_urn
    
    def emit_lineage(
        self,
        source_datasets: List[str],
        target_dataset: str,
        transformation_operation: str = None,
    ) -> None:
        """
        Emit lineage from source datasets to a target dataset.
        
        Args:
            source_datasets: List of source dataset names
            target_dataset: Target dataset name
            transformation_operation: Description of the transformation
        """
        target_urn = self._make_dataset_urn(target_dataset)
        
        upstreams = [
            UpstreamClass(
                dataset=self._make_dataset_urn(source),
                type=DatasetLineageTypeClass.TRANSFORMED,
            )
            for source in source_datasets
        ]
        
        lineage = UpstreamLineageClass(upstreams=upstreams)
        
        self.emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=target_urn,
            aspect=lineage,
        ))
        
        sources_str = ", ".join(source_datasets)
        print(f"[DataHub] Emitted lineage: [{sources_str}] -> {target_dataset}")
    
    def emit_tags(self, dataset_name: str, tags: List[str]) -> None:
        """
        Apply tags to a dataset.
        
        Args:
            dataset_name: Name of the dataset
            tags: List of tag names (will be created if they don't exist)
        """
        dataset_urn = self._make_dataset_urn(dataset_name)
        
        # First, create the tags if they don't exist
        for tag_name in tags:
            tag_urn = str(TagUrn(tag_name))
            tag_properties = TagPropertiesClass(
                name=tag_name,
                description=f"Tag: {tag_name}",
            )
            self.emitter.emit(MetadataChangeProposalWrapper(
                entityUrn=tag_urn,
                aspect=tag_properties,
            ))
        
        # Apply tags to dataset
        tag_associations = [
            TagAssociationClass(tag=str(TagUrn(tag)))
            for tag in tags
        ]
        
        global_tags = GlobalTagsClass(tags=tag_associations)
        
        self.emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=global_tags,
        ))
        
        print(f"[DataHub] Applied tags {tags} to {dataset_name}")
    
    def emit_ownership(
        self,
        dataset_name: str,
        owners: List[Dict[str, str]],
    ) -> None:
        """
        Assign ownership to a dataset.
        
        Args:
            dataset_name: Name of the dataset
            owners: List of dicts with 'id', 'type' ('USER' or 'GROUP'), 
                    and 'ownership_type' ('TECHNICAL_OWNER', 'BUSINESS_OWNER', etc.)
        """
        dataset_urn = self._make_dataset_urn(dataset_name)
        
        # Map ownership type strings to class attributes
        ownership_type_map = {
            "TECHNICAL_OWNER": OwnershipTypeClass.TECHNICAL_OWNER,
            "BUSINESS_OWNER": OwnershipTypeClass.BUSINESS_OWNER,
            "DATA_STEWARD": OwnershipTypeClass.DATA_STEWARD,
            "PRODUCER": OwnershipTypeClass.PRODUCER,
            "CONSUMER": OwnershipTypeClass.CONSUMER,
            "DEVELOPER": OwnershipTypeClass.DEVELOPER,
            "DATAOWNER": OwnershipTypeClass.DATAOWNER,
            "DELEGATE": OwnershipTypeClass.DELEGATE,
            "STAKEHOLDER": OwnershipTypeClass.STAKEHOLDER,
        }
        
        owner_list = []
        for owner in owners:
            if owner.get("type") == "GROUP":
                owner_urn = str(CorpGroupUrn(owner["id"]))
            else:
                owner_urn = str(CorpUserUrn(owner["id"]))
            
            ownership_type = owner.get("ownership_type", "TECHNICAL_OWNER")
            
            owner_list.append(OwnerClass(
                owner=owner_urn,
                type=ownership_type_map.get(ownership_type, OwnershipTypeClass.TECHNICAL_OWNER),
            ))
        
        ownership = OwnershipClass(owners=owner_list)
        
        self.emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=ownership,
        ))
        
        print(f"[DataHub] Assigned ownership for {dataset_name}")
    
    def create_domain(self, domain_id: str, name: str, description: str = None) -> str:
        """
        Create a domain in DataHub.
        
        Args:
            domain_id: Unique identifier for the domain
            name: Display name
            description: Optional description
            
        Returns:
            The domain URN
        """
        domain_urn = str(DomainUrn(domain_id))
        
        domain_props = DomainPropertiesClass(
            name=name,
            description=description or f"Domain: {name}",
        )
        
        self.emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=domain_urn,
            aspect=domain_props,
        ))
        
        print(f"[DataHub] Created domain: {name}")
        return domain_urn
    
    def assign_domain(self, dataset_name: str, domain_id: str) -> None:
        """
        Assign a dataset to a domain.
        
        Args:
            dataset_name: Name of the dataset
            domain_id: Domain identifier
        """
        dataset_urn = self._make_dataset_urn(dataset_name)
        domain_urn = str(DomainUrn(domain_id))
        
        domains = DomainsClass(domains=[domain_urn])
        
        self.emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=domains,
        ))
        
        print(f"[DataHub] Assigned {dataset_name} to domain {domain_id}")
    
    def emit_operation(
        self,
        dataset_name: str,
        operation_type: str = "INSERT",
        num_affected_rows: int = None,
        custom_properties: Dict[str, str] = None,
        run_id: str = None,
    ) -> None:
        """
        Record a data operation (read, write, insert, etc.) on a dataset.
        
        Args:
            dataset_name: Name of the dataset
            operation_type: Type of operation (INSERT, UPDATE, DELETE, CREATE, etc.)
            num_affected_rows: Number of rows affected
            custom_properties: Additional properties
            run_id: Unique run identifier for tracking pipeline executions
        """
        import uuid
        dataset_urn = self._make_dataset_urn(dataset_name)
        
        current_time = int(datetime.now().timestamp() * 1000)
        
        # Include run tracking info in custom properties
        props = custom_properties or {}
        if run_id:
            props["run_id"] = run_id
        props["pipeline_timestamp"] = datetime.now().isoformat()
        
        # Each operation gets a unique timestamp, which DataHub uses to track history
        operation = OperationClass(
            timestampMillis=current_time,
            lastUpdatedTimestamp=current_time,
            operationType=operation_type,
            numAffectedRows=num_affected_rows,
            customProperties=props,
        )
        
        self.emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=operation,
        ))
        
        print(f"[DataHub] Recorded operation {operation_type} on {dataset_name} (run: {run_id or 'default'})")
    
    def emit_assertion_result(
        self,
        assertion_id: str,
        dataset_name: str,
        assertion_type: str,
        result: bool,
        message: str = None,
    ) -> None:
        """
        Emit a data quality assertion result.
        
        Args:
            assertion_id: Unique identifier for the assertion
            dataset_name: Dataset being validated
            assertion_type: Type of assertion (ROW_COUNT, NULL_CHECK, etc.)
            result: True if passed, False if failed
            message: Optional result message
        """
        dataset_urn = self._make_dataset_urn(dataset_name)
        assertion_urn = f"urn:li:assertion:{assertion_id}"
        
        # Create assertion info
        assertion_info = AssertionInfoClass(
            type=AssertionTypeClass.DATASET,
            datasetAssertion=DatasetAssertionInfoClass(
                dataset=dataset_urn,
                scope=DatasetAssertionScopeClass.DATASET_ROWS,
                operator=AssertionStdOperatorClass.NOT_NULL,
            ),
        )
        
        self.emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=assertion_urn,
            aspect=assertion_info,
        ))
        
        # Emit assertion run result
        import uuid
        run_id = str(uuid.uuid4())
        run_event = AssertionRunEventClass(
            timestampMillis=int(datetime.now().timestamp() * 1000),
            runId=run_id,
            assertionUrn=assertion_urn,
            asserteeUrn=dataset_urn,
            status=AssertionRunStatusClass.COMPLETE,
            result=AssertionResultClass(
                type=AssertionResultTypeClass.SUCCESS if result else AssertionResultTypeClass.FAILURE,
                nativeResults={"message": message} if message else None,
            ),
        )
        
        self.emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=assertion_urn,
            aspect=run_event,
        ))
        
        status = "PASSED" if result else "FAILED"
        print(f"[DataHub] Assertion {assertion_id}: {status}")
    
    def close(self):
        """Close the emitter connection."""
        pass  # REST emitter doesn't need explicit close


# Convenience function for quick emission
def emit_csv_dataset(csv_path: Path, description: str = None) -> str:
    """
    Quick helper to emit a CSV file as a dataset.
    
    Args:
        csv_path: Path to the CSV file
        description: Optional description
        
    Returns:
        The dataset URN
    """
    emitter = DataHubEmitter()
    
    # Read CSV to infer schema
    df = pd.read_csv(csv_path)
    
    # Use relative path from project root as dataset name
    try:
        rel_path = csv_path.relative_to(PROJECT_ROOT)
        dataset_name = str(rel_path).replace("\\", "/")
    except ValueError:
        dataset_name = csv_path.name
    
    # Custom properties
    custom_props = {
        "file_path": str(csv_path),
        "row_count": str(len(df)),
        "column_count": str(len(df.columns)),
        "file_size_bytes": str(csv_path.stat().st_size),
    }
    
    return emitter.emit_dataset(
        dataset_name=dataset_name,
        df=df,
        description=description,
        custom_properties=custom_props,
    )


if __name__ == "__main__":
    # Test connection
    print("Testing DataHub connection...")
    emitter = DataHubEmitter()
    
    if emitter.test_connection():
        print("✓ Connected to DataHub!")
    else:
        print("✗ Could not connect to DataHub. Is it running?")
        print(f"  Expected GMS at: {DATAHUB_GMS_URL}")
