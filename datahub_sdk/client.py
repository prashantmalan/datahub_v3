"""
Core DataHub client for the SDK.

This is the main interface developers use to interact with DataHub.
"""
import uuid
from pathlib import Path
from typing import List, Dict, Optional, Union, Any
from datetime import datetime
import pandas as pd

from datahub.emitter.rest_emitter import DatahubRestEmitter
from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.metadata.schema_classes import (
    # Dataset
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
    # Ownership
    OwnershipClass,
    OwnerClass,
    OwnershipTypeClass,
    # Domain
    DomainsClass,
    DomainPropertiesClass,
    # Operations
    OperationClass,
    # Assertions
    AssertionInfoClass,
    AssertionTypeClass,
    DatasetAssertionInfoClass,
    DatasetAssertionScopeClass,
    AssertionStdOperatorClass,
    AssertionResultClass,
    AssertionResultTypeClass,
    AssertionRunEventClass,
    AssertionRunStatusClass,
)
from datahub.metadata.urns import (
    DatasetUrn,
    TagUrn,
    CorpUserUrn,
    CorpGroupUrn,
    DomainUrn,
)

from datahub_sdk.models import (
    DatasetInfo,
    LineageInfo,
    OwnerInfo,
    AssertionResult,
    OwnershipType,
    OperationType,
)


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


class DataHubClient:
    """
    Main client for interacting with DataHub.
    
    This client provides a clean, developer-friendly API for:
    - Registering datasets with automatic schema inference
    - Emitting data lineage
    - Applying tags and ownership
    - Recording data quality assertions
    - Tracking pipeline runs
    
    Example:
        >>> from datahub_sdk import DataHubClient
        >>> 
        >>> # Basic usage
        >>> client = DataHubClient()
        >>> client.register_dataset("my_data.csv", df, description="My dataset")
        >>> 
        >>> # With context manager (auto-cleanup)
        >>> with DataHubClient() as client:
        ...     client.register_dataset("data.csv", df)
        ...     client.emit_lineage(["source.csv"], "target.csv")
        >>> 
        >>> # Custom connection
        >>> client = DataHubClient(gms_url="http://datahub:8080")
    
    Args:
        gms_url: DataHub GMS server URL (default: http://localhost:8080)
        platform: Data platform name (default: "file")
        env: Environment (default: "PROD")
    """
    
    # Default configuration
    DEFAULT_GMS_URL = "http://localhost:8080"
    DEFAULT_PLATFORM = "file"
    DEFAULT_ENV = "PROD"
    
    def __init__(
        self,
        gms_url: str = None,
        platform: str = None,
        env: str = None,
        auto_test_connection: bool = True,
    ):
        self.gms_url = gms_url or self.DEFAULT_GMS_URL
        self.platform = platform or self.DEFAULT_PLATFORM
        self.env = env or self.DEFAULT_ENV
        
        self._emitter = DatahubRestEmitter(gms_server=self.gms_url)
        self._connected = False
        self._current_run_id = None
        
        if auto_test_connection:
            self._connected = self.test_connection()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False
    
    def test_connection(self) -> bool:
        """
        Test connection to DataHub GMS.
        
        Returns:
            True if connected, False otherwise
        
        Example:
            >>> if client.test_connection():
            ...     print("Connected!")
        """
        try:
            self._emitter.test_connection()
            self._connected = True
            return True
        except Exception as e:
            print(f"[DataHub SDK] Connection failed: {e}")
            self._connected = False
            return False
    
    @property
    def is_connected(self) -> bool:
        """Check if client is connected to DataHub."""
        return self._connected
    
    def close(self):
        """Close the client connection."""
        pass  # REST emitter doesn't need explicit close
    
    # =========================================================================
    # DATASET REGISTRATION
    # =========================================================================
    
    def _make_dataset_urn(self, dataset_name: str) -> str:
        """Create a dataset URN from a name."""
        return str(DatasetUrn(
            platform=self.platform,
            name=dataset_name,
            env=self.env,
        ))
    
    def _infer_schema(self, df: pd.DataFrame) -> List[SchemaFieldClass]:
        """Infer schema fields from a pandas DataFrame."""
        fields = []
        for col_name, dtype in df.dtypes.items():
            dtype_str = str(dtype)
            type_class = DTYPE_MAPPING.get(dtype_str, StringTypeClass)
            fields.append(SchemaFieldClass(
                fieldPath=str(col_name),
                type=SchemaFieldDataTypeClass(type=type_class()),
                nativeDataType=dtype_str,
                description=f"Column: {col_name}",
            ))
        return fields
    
    def register_dataset(
        self,
        name: str,
        df: pd.DataFrame = None,
        description: str = None,
        custom_properties: Dict[str, str] = None,
        tags: List[str] = None,
        owners: List[Union[OwnerInfo, Dict]] = None,
        domain: str = None,
    ) -> str:
        """
        Register a dataset with DataHub.
        
        This is the primary method for adding datasets to the catalog.
        Automatically infers schema from DataFrame if provided.
        
        Args:
            name: Dataset name/path (e.g., "data/raw/positions.csv")
            df: Optional pandas DataFrame for schema inference
            description: Human-readable description
            custom_properties: Additional key-value properties
            tags: List of tag names to apply
            owners: List of owners (OwnerInfo objects or dicts)
            domain: Domain to assign
        
        Returns:
            The dataset URN
        
        Example:
            >>> # Simple registration
            >>> client.register_dataset("positions.csv", df)
            >>> 
            >>> # Full registration with metadata
            >>> client.register_dataset(
            ...     name="data/processed/daily_pnl.csv",
            ...     df=daily_pnl_df,
            ...     description="Daily P&L by fund and strategy",
            ...     tags=["derived", "performance", "eod"],
            ...     owners=[OwnerInfo("data-engineering", "GROUP")],
            ...     domain="investment",
            ...     custom_properties={"refresh": "daily", "source": "positions"},
            ... )
        """
        dataset_urn = self._make_dataset_urn(name)
        
        # Add run tracking to custom properties
        props = custom_properties or {}
        if self._current_run_id:
            props["run_id"] = self._current_run_id
        props["registered_at"] = datetime.now().isoformat()
        
        # Dataset properties
        properties = DatasetPropertiesClass(
            name=name,
            description=description or f"Dataset: {name}",
            customProperties=props,
        )
        self._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=properties,
        ))
        
        # Schema from DataFrame
        if df is not None:
            schema_fields = self._infer_schema(df)
            schema = SchemaMetadataClass(
                schemaName=name,
                platform=f"urn:li:dataPlatform:{self.platform}",
                version=0,
                hash="",
                platformSchema=OtherSchemaClass(rawSchema=""),
                fields=schema_fields,
            )
            self._emitter.emit(MetadataChangeProposalWrapper(
                entityUrn=dataset_urn,
                aspect=schema,
            ))
        
        # Apply tags if provided
        if tags:
            self.apply_tags(name, tags)
        
        # Apply ownership if provided
        if owners:
            self.apply_ownership(name, owners)
        
        # Assign domain if provided
        if domain:
            self.assign_domain(name, domain)
        
        print(f"[DataHub SDK] Registered dataset: {name}")
        return dataset_urn
    
    # =========================================================================
    # LINEAGE
    # =========================================================================
    
    def emit_lineage(
        self,
        sources: List[str],
        target: str,
        transformation: str = None,
    ) -> None:
        """
        Emit data lineage from sources to target.
        
        Args:
            sources: List of source dataset names
            target: Target dataset name
            transformation: Optional description of the transformation
        
        Example:
            >>> # Simple lineage
            >>> client.emit_lineage(
            ...     sources=["positions.csv", "securities.csv"],
            ...     target="enriched_positions.csv",
            ... )
            >>> 
            >>> # With transformation description
            >>> client.emit_lineage(
            ...     sources=["trades.csv"],
            ...     target="trade_analytics.csv",
            ...     transformation="Aggregate by fund, venue, counterparty",
            ... )
        """
        target_urn = self._make_dataset_urn(target)
        
        upstreams = [
            UpstreamClass(
                dataset=self._make_dataset_urn(source),
                type=DatasetLineageTypeClass.TRANSFORMED,
            )
            for source in sources
        ]
        
        lineage = UpstreamLineageClass(upstreams=upstreams)
        self._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=target_urn,
            aspect=lineage,
        ))
        
        print(f"[DataHub SDK] Emitted lineage: {sources} -> {target}")
    
    # =========================================================================
    # OPERATIONS (Run Tracking)
    # =========================================================================
    
    def record_operation(
        self,
        dataset: str,
        operation: Union[OperationType, str] = OperationType.INSERT,
        rows_affected: int = None,
        custom_properties: Dict[str, str] = None,
    ) -> None:
        """
        Record a data operation on a dataset.
        
        Use this to track INSERT, UPDATE, DELETE operations
        for audit trail and freshness monitoring.
        
        Args:
            dataset: Dataset name
            operation: Type of operation (INSERT, UPDATE, DELETE, etc.)
            rows_affected: Number of rows affected
            custom_properties: Additional properties
        
        Example:
            >>> client.record_operation(
            ...     dataset="daily_pnl.csv",
            ...     operation=OperationType.INSERT,
            ...     rows_affected=len(df),
            ... )
        """
        dataset_urn = self._make_dataset_urn(dataset)
        current_time = int(datetime.now().timestamp() * 1000)
        
        props = custom_properties or {}
        if self._current_run_id:
            props["run_id"] = self._current_run_id
        props["timestamp"] = datetime.now().isoformat()
        
        op_type = operation.value if isinstance(operation, OperationType) else operation
        
        operation_aspect = OperationClass(
            timestampMillis=current_time,
            lastUpdatedTimestamp=current_time,
            operationType=op_type,
            numAffectedRows=rows_affected,
            customProperties=props,
        )
        
        self._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=operation_aspect,
        ))
        
        print(f"[DataHub SDK] Recorded {op_type} on {dataset}")
    
    # =========================================================================
    # TAGS
    # =========================================================================
    
    def apply_tags(self, dataset: str, tags: List[str]) -> None:
        """
        Apply tags to a dataset.
        
        Tags are created automatically if they don't exist.
        
        Args:
            dataset: Dataset name
            tags: List of tag names
        
        Example:
            >>> client.apply_tags("positions.csv", ["pii", "book-of-record", "eod"])
        """
        dataset_urn = self._make_dataset_urn(dataset)
        
        # Create tags if they don't exist
        for tag_name in tags:
            tag_urn = str(TagUrn(tag_name))
            self._emitter.emit(MetadataChangeProposalWrapper(
                entityUrn=tag_urn,
                aspect=TagPropertiesClass(name=tag_name, description=f"Tag: {tag_name}"),
            ))
        
        # Apply to dataset
        tag_associations = [TagAssociationClass(tag=str(TagUrn(tag))) for tag in tags]
        self._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=GlobalTagsClass(tags=tag_associations),
        ))
        
        print(f"[DataHub SDK] Applied tags {tags} to {dataset}")
    
    # =========================================================================
    # OWNERSHIP
    # =========================================================================
    
    def apply_ownership(
        self,
        dataset: str,
        owners: List[Union[OwnerInfo, Dict[str, str]]],
    ) -> None:
        """
        Assign owners to a dataset.
        
        Args:
            dataset: Dataset name
            owners: List of OwnerInfo objects or dicts
        
        Example:
            >>> # Using OwnerInfo
            >>> client.apply_ownership("positions.csv", [
            ...     OwnerInfo("data-engineering", "GROUP", OwnershipType.TECHNICAL_OWNER),
            ...     OwnerInfo("portfolio-management", "GROUP", OwnershipType.BUSINESS_OWNER),
            ... ])
            >>> 
            >>> # Using dicts (simpler)
            >>> client.apply_ownership("positions.csv", [
            ...     {"id": "data-engineering", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
            ... ])
        """
        dataset_urn = self._make_dataset_urn(dataset)
        
        ownership_type_map = {
            "TECHNICAL_OWNER": OwnershipTypeClass.TECHNICAL_OWNER,
            "BUSINESS_OWNER": OwnershipTypeClass.BUSINESS_OWNER,
            "DATA_STEWARD": OwnershipTypeClass.DATA_STEWARD,
            "PRODUCER": OwnershipTypeClass.PRODUCER,
            "CONSUMER": OwnershipTypeClass.CONSUMER,
            "DEVELOPER": OwnershipTypeClass.DEVELOPER,
            "DATAOWNER": OwnershipTypeClass.DATAOWNER,
        }
        
        owner_list = []
        for owner in owners:
            if isinstance(owner, OwnerInfo):
                owner_dict = owner.to_dict()
            else:
                owner_dict = owner
            
            if owner_dict.get("type") == "GROUP":
                owner_urn = str(CorpGroupUrn(owner_dict["id"]))
            else:
                owner_urn = str(CorpUserUrn(owner_dict["id"]))
            
            ownership_type_str = owner_dict.get("ownership_type", "TECHNICAL_OWNER")
            ownership_type = ownership_type_map.get(
                ownership_type_str,
                OwnershipTypeClass.TECHNICAL_OWNER,
            )
            
            owner_list.append(OwnerClass(owner=owner_urn, type=ownership_type))
        
        self._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=OwnershipClass(owners=owner_list),
        ))
        
        print(f"[DataHub SDK] Applied ownership to {dataset}")
    
    # =========================================================================
    # DOMAINS
    # =========================================================================
    
    def create_domain(
        self,
        domain_id: str,
        name: str,
        description: str = None,
    ) -> str:
        """
        Create a domain in DataHub.
        
        Args:
            domain_id: Unique domain identifier
            name: Display name
            description: Domain description
        
        Returns:
            Domain URN
        
        Example:
            >>> client.create_domain("risk", "Risk Management", "Risk analytics data")
        """
        domain_urn = str(DomainUrn(domain_id))
        
        self._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=domain_urn,
            aspect=DomainPropertiesClass(
                name=name,
                description=description or f"Domain: {name}",
            ),
        ))
        
        print(f"[DataHub SDK] Created domain: {name}")
        return domain_urn
    
    def assign_domain(self, dataset: str, domain_id: str) -> None:
        """
        Assign a dataset to a domain.
        
        Args:
            dataset: Dataset name
            domain_id: Domain identifier
        
        Example:
            >>> client.assign_domain("positions.csv", "investment")
        """
        dataset_urn = self._make_dataset_urn(dataset)
        domain_urn = str(DomainUrn(domain_id))
        
        self._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=DomainsClass(domains=[domain_urn]),
        ))
        
        print(f"[DataHub SDK] Assigned {dataset} to domain {domain_id}")
    
    # =========================================================================
    # DATA QUALITY ASSERTIONS
    # =========================================================================
    
    def emit_assertion(
        self,
        assertion_id: str,
        dataset: str,
        passed: bool,
        message: str = None,
        description: str = None,
        dimension: str = None,
        column: str = None,
        # Detailed metrics
        total_rows: int = None,
        passed_rows: int = None,
        failed_rows: int = None,
        score: float = None,
        threshold: float = None,
        sample_failures: List[str] = None,
    ) -> None:
        """
        Emit a data quality assertion result with detailed metrics.
        
        Args:
            assertion_id: Unique assertion identifier
            dataset: Dataset being validated
            passed: Whether the assertion passed
            message: Detailed result message
            description: Human-readable assertion description
            dimension: BCBS 239 dimension (accuracy, completeness, uniqueness, etc.)
            column: Column being validated (if column-level check)
            total_rows: Total rows evaluated
            passed_rows: Rows that passed the check
            failed_rows: Rows that failed the check
            score: Actual score (0-100)
            threshold: Pass threshold (0-100)
            sample_failures: Sample of failed values
        
        Example:
            >>> # Uniqueness check with details
            >>> duplicates = df["trade_id"].duplicated().sum()
            >>> client.emit_assertion(
            ...     assertion_id="unique_trade_id",
            ...     dataset="trades.csv",
            ...     passed=(duplicates == 0),
            ...     description="Trade ID must be unique",
            ...     dimension="uniqueness",
            ...     column="trade_id",
            ...     total_rows=len(df),
            ...     passed_rows=len(df) - duplicates,
            ...     failed_rows=int(duplicates),
            ...     score=100 * (1 - duplicates / len(df)),
            ...     threshold=100,
            ...     sample_failures=df[df["trade_id"].duplicated()]["trade_id"].head(5).tolist(),
            ... )
        """
        dataset_urn = self._make_dataset_urn(dataset)
        assertion_urn = f"urn:li:assertion:{assertion_id}"
        
        # Build custom properties for BCBS 239 and detailed metrics
        custom_props = {}
        if dimension:
            custom_props["bcbs239_dimension"] = dimension
            custom_props["category"] = f"BCBS 239 - {dimension.title()}"
        if column:
            custom_props["column"] = column
        if threshold is not None:
            custom_props["threshold"] = f"{threshold}%"
        if score is not None:
            custom_props["actual_score"] = f"{score:.2f}%"
        
        # Build description with rule details
        if not description:
            if dimension and column:
                desc_parts = [f"[{dimension.upper()}] Column '{column}'"]
                if threshold is not None:
                    desc_parts.append(f"must achieve >= {threshold}%")
                description = " ".join(desc_parts)
            elif dimension:
                desc_parts = [f"[{dimension.upper()}] Dataset validation"]
                if threshold is not None:
                    desc_parts.append(f"(threshold: {threshold}%)")
                description = " ".join(desc_parts)
            else:
                description = f"Assertion: {assertion_id}"
        
        # Create assertion definition
        assertion_info = AssertionInfoClass(
            type=AssertionTypeClass.DATASET,
            description=description,
            customProperties=custom_props if custom_props else None,
            datasetAssertion=DatasetAssertionInfoClass(
                dataset=dataset_urn,
                scope=DatasetAssertionScopeClass.DATASET_COLUMN if column else DatasetAssertionScopeClass.DATASET_ROWS,
                operator=AssertionStdOperatorClass.NOT_NULL,
                fields=[f"urn:li:schemaField:({dataset_urn},{column})"] if column else None,
            ),
        )
        self._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=assertion_urn,
            aspect=assertion_info,
        ))
        
        # Build native results with detailed info
        native_results = {}
        if message:
            native_results["message"] = message
        if column:
            native_results["column"] = column
        if total_rows is not None:
            native_results["total_rows"] = str(total_rows)
        if passed_rows is not None:
            native_results["passed_rows"] = str(passed_rows)
        if failed_rows is not None:
            native_results["failed_rows"] = str(failed_rows)
        if score is not None:
            native_results["score"] = f"{score:.2f}%"
        if threshold is not None:
            native_results["threshold"] = f"{threshold}%"
        if sample_failures:
            native_results["sample_failures"] = ", ".join(str(v) for v in sample_failures[:10])
        if dimension:
            native_results["bcbs239_dimension"] = dimension
        
        # Build summary message
        if not native_results.get("message"):
            if total_rows and failed_rows is not None:
                native_results["message"] = f"{passed_rows or (total_rows - failed_rows)}/{total_rows} rows passed ({score:.1f}%)" if score else f"{failed_rows} failures out of {total_rows} rows"
        
        # Emit run result with detailed metrics
        run_event = AssertionRunEventClass(
            timestampMillis=int(datetime.now().timestamp() * 1000),
            runId=self._current_run_id or str(uuid.uuid4()),
            assertionUrn=assertion_urn,
            asserteeUrn=dataset_urn,
            status=AssertionRunStatusClass.COMPLETE,
            result=AssertionResultClass(
                type=AssertionResultTypeClass.SUCCESS if passed else AssertionResultTypeClass.FAILURE,
                rowCount=total_rows,
                missingCount=failed_rows if dimension == "completeness" else None,
                unexpectedCount=failed_rows if dimension in ("uniqueness", "validity", "conformity") else None,
                actualAggValue=score,
                nativeResults=native_results if native_results else None,
            ),
        )
        self._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=assertion_urn,
            aspect=run_event,
        ))
        
        status = "PASSED" if passed else "FAILED"
        print(f"[DataHub SDK] Assertion {assertion_id}: {status}")
    
    # =========================================================================
    # PIPELINE RUN TRACKING
    # =========================================================================
    
    def start_run(self, pipeline_name: str = None) -> str:
        """
        Start tracking a new pipeline run.
        
        All subsequent operations will be tagged with this run ID.
        
        Args:
            pipeline_name: Name for the pipeline run
        
        Returns:
            Unique run ID
        
        Example:
            >>> run_id = client.start_run("daily_etl")
            >>> # ... do ETL operations ...
            >>> client.end_run()
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name = pipeline_name or "pipeline"
        self._current_run_id = f"{name}_{timestamp}_{uuid.uuid4().hex[:6]}"
        print(f"[DataHub SDK] Started run: {self._current_run_id}")
        return self._current_run_id
    
    def end_run(self) -> None:
        """End the current pipeline run tracking."""
        if self._current_run_id:
            print(f"[DataHub SDK] Ended run: {self._current_run_id}")
            self._current_run_id = None
    
    @property
    def current_run_id(self) -> Optional[str]:
        """Get the current run ID."""
        return self._current_run_id

    # =========================================================================
    # DATASET PROFILING (STATS TAB)
    # =========================================================================
    
    def emit_profile(
        self,
        df: pd.DataFrame,
        dataset: str,
        sample_size: int = None,
    ) -> None:
        """
        Profile a DataFrame and emit statistics to DataHub.
        
        This populates the Stats tab with row counts, column statistics,
        null percentages, and value distributions.
        
        Args:
            df: DataFrame to profile
            dataset: Dataset name
            sample_size: Sample size for large datasets
        
        Example:
            >>> client.emit_profile(df, "positions.csv")
        """
        from datahub_sdk.profiling import DatasetProfiler
        
        profiler = DatasetProfiler(
            gms_url=self.gms_url,
            platform=self.platform,
        )
        profiler.profile_and_emit(df, dataset, env=self.env, sample_size=sample_size)
    
    # =========================================================================
    # DATA QUALITY (BCBS 239)
    # =========================================================================
    
    def run_quality_checks(
        self,
        df: pd.DataFrame,
        dataset: str,
        emit_assertions: bool = True,
        id_columns: List[str] = None,
        date_columns: List[str] = None,
        numeric_columns: List[str] = None,
    ):
        """
        Run BCBS 239 data quality checks and emit assertions.
        
        Args:
            df: DataFrame to check
            dataset: Dataset name
            emit_assertions: Whether to emit assertions to DataHub
            id_columns: Columns that should be unique
            date_columns: Columns containing dates
            numeric_columns: Columns that should be numeric
        
        Returns:
            DQReport with all check results
        
        Example:
            >>> report = client.run_quality_checks(df, "positions.csv")
            >>> print(f"Score: {report.overall_score}%")
        """
        from datahub_sdk.data_quality import DataQualityChecker, DQReport
        
        checker = DataQualityChecker()
        report = checker.run_standard_checks(
            df, dataset,
            id_columns=id_columns,
            date_columns=date_columns,
            numeric_columns=numeric_columns,
        )
        
        if emit_assertions:
            for result in report.results:
                # Create unique assertion ID per dataset
                # Clean dataset name for URN (remove special chars)
                clean_name = dataset.replace('.', '_').replace('/', '_').replace(' ', '_')
                assertion_id = f"{clean_name}_{result.rule_id}"
                
                self.emit_assertion(
                    assertion_id=assertion_id,
                    dataset=dataset,
                    passed=result.passed,
                    message=result.message,
                    description=f"[BCBS 239 - {result.dimension.value.upper()}] {result.message}",
                    dimension=result.dimension.value,
                    column=result.column,
                    total_rows=result.total_count,
                    passed_rows=result.total_count - result.failed_count,
                    failed_rows=result.failed_count,
                    score=result.score,
                    threshold=95.0,  # Default BCBS 239 threshold
                    sample_failures=result.sample_failures[:10] if result.sample_failures else None,
                )
        
        return report
    
    # =========================================================================
    # CONFIG-BASED REGISTRATION
    # =========================================================================
    
    def register_with_config(
        self,
        df: pd.DataFrame,
        dataset: str,
        config_dir: str = "./config",
        emit_profile: bool = True,
        run_quality_checks: bool = True,
    ) -> None:
        """
        Register a dataset using configuration from CSV files.
        
        Automatically applies:
        - Domain from datasets.csv
        - Tags from datasets.csv
        - Ownership from ownership_mapping.csv
        - Profile statistics
        - Data quality checks
        
        Args:
            df: DataFrame to register
            dataset: Dataset name
            config_dir: Path to config directory
            emit_profile: Whether to emit profile statistics
            run_quality_checks: Whether to run DQ checks
        
        Example:
            >>> client.register_with_config(df, "positions.csv")
        """
        from datahub_sdk.config_loader import ConfigLoader
        
        config = ConfigLoader(config_dir)
        config.load_all()
        
        # Get dataset config
        ds_config = config.get_dataset_config(dataset)
        if ds_config:
            description = ds_config.description
            domain = ds_config.domain
            tags = ds_config.tags
        else:
            description = None
            domain = None
            tags = []
        
        # Get owners from mapping
        owners = config.get_owners_for_dataset(dataset)
        
        # Register dataset with all metadata
        self.register_dataset(
            name=dataset,
            df=df,
            description=description,
            tags=tags,
            owners=owners,
            domain=domain,
            custom_properties={
                "source_system": ds_config.source_system if ds_config else "",
                "refresh_frequency": ds_config.refresh_frequency if ds_config else "",
                "sla_time": ds_config.sla_time if ds_config else "",
                "criticality": ds_config.criticality if ds_config else "",
            },
        )
        
        # Emit profile
        if emit_profile:
            self.emit_profile(df, dataset)
        
        # Run quality checks
        if run_quality_checks:
            self.run_quality_checks(df, dataset)
    
    # =========================================================================
    # COMPREHENSIVE EMIT FUNCTION
    # =========================================================================
    
    def emit_metadata(
        self,
        dataset: str,
        df: pd.DataFrame = None,
        description: str = None,
        tags: List[str] = None,
        owners: List[Union[OwnerInfo, Dict]] = None,
        domain: str = None,
        sources: List[str] = None,
        transformation: str = None,
        custom_properties: Dict[str, str] = None,
        emit_profile: bool = True,
        run_dq_checks: bool = True,
        use_config: bool = True,
        config_dir: str = "./config",
    ) -> Dict[str, Any]:
        """
        Comprehensive function to emit all metadata for a dataset.
        
        This is the main entry point for pipelines to register datasets
        with full metadata. It combines:
        - Dataset registration with schema
        - Static config (domains, tags, ownership) from CSV
        - Dynamic metadata (row counts, profiling) from pipeline
        - Data lineage
        - Data quality assertions
        - Profile statistics for Stats tab
        
        Args:
            dataset: Dataset name (e.g., "positions.csv")
            df: DataFrame (required for schema, profile, DQ)
            description: Override description (else from config)
            tags: Additional tags (merged with config)
            owners: Additional owners (merged with config)
            domain: Override domain (else from config)
            sources: Source datasets for lineage
            transformation: Lineage transformation description
            custom_properties: Additional properties
            emit_profile: Emit profile statistics
            run_dq_checks: Run data quality checks
            use_config: Load settings from CSV config files
            config_dir: Path to config directory
        
        Returns:
            Dictionary with registration results
        
        Example:
            >>> # Simple: just dataset and DataFrame
            >>> client.emit_metadata("positions.csv", df)
            >>> 
            >>> # With lineage
            >>> client.emit_metadata(
            ...     "enriched_positions.csv",
            ...     df=enriched_df,
            ...     sources=["positions.csv", "securities.csv"],
            ...     transformation="JOIN + P&L calculation",
            ... )
            >>> 
            >>> # Override config
            >>> client.emit_metadata(
            ...     "custom.csv",
            ...     df=df,
            ...     domain="custom_domain",
            ...     tags=["custom-tag"],
            ...     use_config=False,
            ... )
        """
        results = {
            "dataset": dataset,
            "row_count": len(df) if df is not None else None,
            "profile_emitted": False,
            "dq_passed": None,
            "dq_score": None,
            "lineage_emitted": False,
        }
        
        # Merge with config if enabled
        config_tags = []
        config_owners = []
        config_domain = None
        config_description = None
        config_properties = {}
        
        if use_config:
            try:
                from datahub_sdk.config_loader import ConfigLoader
                config = ConfigLoader(config_dir)
                config.load_all()
                
                ds_config = config.get_dataset_config(dataset)
                if ds_config:
                    config_description = ds_config.description
                    config_domain = ds_config.domain
                    config_tags = ds_config.tags
                    config_properties = {
                        "source_system": ds_config.source_system,
                        "refresh_frequency": ds_config.refresh_frequency,
                        "sla_time": ds_config.sla_time,
                        "criticality": ds_config.criticality,
                    }
                
                config_owners = config.get_owners_for_dataset(dataset)
            except Exception as e:
                print(f"[DataHub SDK] Warning: Could not load config: {e}")
        
        # Merge settings
        final_description = description or config_description
        final_domain = domain or config_domain
        final_tags = list(set((tags or []) + config_tags))
        final_owners = (owners or []) + config_owners
        final_properties = {**(config_properties or {}), **(custom_properties or {})}
        
        # Add dynamic properties
        if df is not None:
            final_properties["row_count"] = str(len(df))
            final_properties["column_count"] = str(len(df.columns))
        final_properties["registered_at"] = datetime.now().isoformat()
        if self._current_run_id:
            final_properties["run_id"] = self._current_run_id
        
        # Register dataset
        if df is not None:
            self.register_dataset(
                name=dataset,
                df=df,
                description=final_description,
                tags=final_tags,
                owners=final_owners,
                domain=final_domain,
                custom_properties=final_properties,
            )
        else:
            # Register without DataFrame
            self._emit_dataset_properties(
                dataset, final_description, final_properties
            )
            if final_tags:
                self.apply_tags(dataset, final_tags)
            if final_owners:
                self.apply_ownership(dataset, final_owners)
            if final_domain:
                self.assign_domain(dataset, final_domain)
        
        # Emit lineage if sources provided
        if sources:
            self.emit_lineage(sources, dataset, transformation)
            results["lineage_emitted"] = True
        
        # Emit profile
        if emit_profile and df is not None:
            try:
                self.emit_profile(df, dataset)
                results["profile_emitted"] = True
            except Exception as e:
                print(f"[DataHub SDK] Warning: Profile emission failed: {e}")
        
        # Run DQ checks
        if run_dq_checks and df is not None:
            try:
                report = self.run_quality_checks(df, dataset)
                results["dq_passed"] = report.passed
                results["dq_score"] = report.overall_score
            except Exception as e:
                print(f"[DataHub SDK] Warning: DQ checks failed: {e}")
        
        return results
    
    def _emit_dataset_properties(
        self,
        dataset: str,
        description: str = None,
        custom_properties: Dict[str, str] = None,
    ) -> None:
        """Emit dataset properties without a DataFrame."""
        dataset_urn = self._make_dataset_urn(dataset)
        
        props = DatasetPropertiesClass(
            name=dataset,
            description=description,
            customProperties=custom_properties or {},
        )
        
        self._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=props,
        ))
