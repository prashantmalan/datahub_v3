"""
Context managers for DataHub pipeline tracking.

These provide a clean way to manage pipeline runs and
ensure proper cleanup even if errors occur.
"""
from typing import Optional, List
from datetime import datetime
import uuid

from datahub_sdk.client import DataHubClient
from datahub_sdk.models import OperationType


class PipelineContext:
    """
    Context manager for tracking a complete pipeline run.
    
    Automatically starts and ends run tracking, records operations,
    and handles cleanup on errors.
    
    Example:
        >>> with PipelineContext("daily_etl") as ctx:
        ...     # Load data
        ...     positions_df = ctx.load_dataset("data/raw/positions.csv")
        ...     
        ...     # Transform
        ...     enriched = positions_df.merge(securities_df)
        ...     
        ...     # Save and register
        ...     ctx.save_dataset(
        ...         df=enriched,
        ...         path="data/processed/enriched.csv",
        ...         sources=["positions.csv", "securities.csv"],
        ...         tags=["derived"],
        ...     )
        >>> 
        >>> # Run ID is accessible
        >>> print(f"Completed run: {ctx.run_id}")
    
    Args:
        pipeline_name: Name of the pipeline
        client: Optional DataHubClient (creates one if not provided)
        emit_to_datahub: Whether to emit to DataHub (set False for testing)
    """
    
    def __init__(
        self,
        pipeline_name: str,
        client: DataHubClient = None,
        emit_to_datahub: bool = True,
    ):
        self.pipeline_name = pipeline_name
        self.emit_to_datahub = emit_to_datahub
        self._client = client
        self._run_id: Optional[str] = None
        self._start_time: Optional[datetime] = None
        self._datasets_registered: List[str] = []
        self._steps_completed: int = 0
    
    def __enter__(self) -> "PipelineContext":
        if self.emit_to_datahub:
            if self._client is None:
                self._client = DataHubClient()
            self._run_id = self._client.start_run(self.pipeline_name)
        
        self._start_time = datetime.now()
        print(f"[Pipeline] Started: {self.pipeline_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = (datetime.now() - self._start_time).total_seconds()
        
        if exc_type is not None:
            print(f"[Pipeline] Failed: {self.pipeline_name} ({elapsed:.2f}s)")
            print(f"[Pipeline] Error: {exc_val}")
        else:
            print(f"[Pipeline] Completed: {self.pipeline_name} ({elapsed:.2f}s)")
            print(f"[Pipeline] Datasets registered: {len(self._datasets_registered)}")
        
        if self.emit_to_datahub and self._client:
            self._client.end_run()
        
        return False  # Don't suppress exceptions
    
    @property
    def run_id(self) -> Optional[str]:
        """Get the current run ID."""
        return self._run_id
    
    @property
    def client(self) -> DataHubClient:
        """Get the DataHub client."""
        return self._client
    
    def load_dataset(
        self,
        path: str,
        description: str = None,
        register: bool = True,
    ) -> "pd.DataFrame":
        """
        Load a dataset and optionally register it.
        
        Args:
            path: Path to CSV file
            description: Dataset description
            register: Whether to register with DataHub
        
        Returns:
            Loaded DataFrame
        """
        import pandas as pd
        from pathlib import Path
        
        df = pd.read_csv(path)
        
        if register and self.emit_to_datahub:
            # Normalize path for dataset name
            dataset_name = str(Path(path)).replace("\\", "/")
            self._client.register_dataset(
                name=dataset_name,
                df=df,
                description=description or f"Source dataset: {Path(path).name}",
            )
            self._datasets_registered.append(dataset_name)
        
        return df
    
    def save_dataset(
        self,
        df: "pd.DataFrame",
        path: str,
        sources: List[str] = None,
        description: str = None,
        tags: List[str] = None,
        domain: str = None,
    ) -> str:
        """
        Save a dataset and register it with lineage.
        
        Args:
            df: DataFrame to save
            path: Output path
            sources: Source dataset names for lineage
            description: Dataset description
            tags: Tags to apply
            domain: Domain to assign
        
        Returns:
            Dataset name
        """
        from pathlib import Path
        
        # Save to CSV
        df.to_csv(path, index=False)
        
        # Normalize path
        dataset_name = str(Path(path)).replace("\\", "/")
        
        if self.emit_to_datahub:
            # Register dataset
            self._client.register_dataset(
                name=dataset_name,
                df=df,
                description=description,
                tags=tags,
                domain=domain,
                custom_properties={
                    "row_count": str(len(df)),
                    "step": str(self._steps_completed + 1),
                },
            )
            
            # Emit lineage if sources provided
            if sources:
                self._client.emit_lineage(sources, dataset_name)
            
            # Record operation
            self._client.record_operation(
                dataset=dataset_name,
                operation=OperationType.INSERT,
                rows_affected=len(df),
            )
            
            self._datasets_registered.append(dataset_name)
        
        self._steps_completed += 1
        return dataset_name
    
    def emit_assertion(
        self,
        assertion_id: str,
        dataset: str,
        passed: bool,
        message: str = None,
    ) -> None:
        """
        Emit a data quality assertion.
        
        Args:
            assertion_id: Unique assertion ID
            dataset: Dataset being validated
            passed: Whether assertion passed
            message: Result message
        """
        if self.emit_to_datahub:
            self._client.emit_assertion(assertion_id, dataset, passed, message)


class StepContext:
    """
    Context manager for a single pipeline step.
    
    Use this within a PipelineContext for finer-grained tracking.
    
    Example:
        >>> with PipelineContext("etl") as pipeline:
        ...     with StepContext(pipeline, "load_data") as step:
        ...         df = pd.read_csv("input.csv")
        ...         step.register_dataset("input.csv", df)
        ...     
        ...     with StepContext(pipeline, "transform") as step:
        ...         result = transform(df)
        ...         step.register_dataset("output.csv", result, sources=["input.csv"])
    """
    
    def __init__(
        self,
        pipeline_ctx: PipelineContext,
        step_name: str,
    ):
        self.pipeline = pipeline_ctx
        self.step_name = step_name
        self._start_time: Optional[datetime] = None
        self._datasets: List[str] = []
    
    def __enter__(self) -> "StepContext":
        self._start_time = datetime.now()
        print(f"  [Step] Started: {self.step_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = (datetime.now() - self._start_time).total_seconds()
        
        if exc_type is not None:
            print(f"  [Step] Failed: {self.step_name} ({elapsed:.2f}s)")
        else:
            print(f"  [Step] Completed: {self.step_name} ({elapsed:.2f}s)")
        
        return False
    
    def register_dataset(
        self,
        name: str,
        df: "pd.DataFrame",
        sources: List[str] = None,
        **kwargs,
    ) -> str:
        """Register a dataset created in this step."""
        if self.pipeline.emit_to_datahub:
            self.pipeline.client.register_dataset(name, df, **kwargs)
            if sources:
                self.pipeline.client.emit_lineage(sources, name)
        self._datasets.append(name)
        return name
