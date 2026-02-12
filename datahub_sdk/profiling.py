"""
Dataset Profiling for DataHub Stats.

Generates and emits DatasetProfile aspects to populate the Stats tab
with meaningful statistics like row counts, column distributions, etc.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field

from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.emitter.rest_emitter import DatahubRestEmitter
from datahub.metadata.schema_classes import (
    DatasetProfileClass,
    DatasetFieldProfileClass,
    QuantileClass,
    ValueFrequencyClass,
    HistogramClass,
)
from datahub.metadata.urns import DatasetUrn


@dataclass
class ColumnProfile:
    """Profile statistics for a single column."""
    name: str
    type: str
    
    # Counts
    row_count: int = 0
    null_count: int = 0
    null_percentage: float = 0.0
    unique_count: int = 0
    unique_percentage: float = 0.0
    
    # Numeric stats
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    mean: Optional[float] = None
    median: Optional[float] = None
    std_dev: Optional[float] = None
    
    # Quantiles
    quantiles: Dict[str, float] = field(default_factory=dict)
    
    # Value distribution (for categorical)
    top_values: List[Dict[str, Any]] = field(default_factory=list)
    
    # String stats
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    avg_length: Optional[float] = None
    
    def to_datahub(self) -> DatasetFieldProfileClass:
        """Convert to DataHub field profile."""
        profile = DatasetFieldProfileClass(
            fieldPath=self.name,
            uniqueCount=self.unique_count,
            uniqueProportion=self.unique_percentage / 100 if self.unique_percentage else None,
            nullCount=self.null_count,
            nullProportion=self.null_percentage / 100 if self.null_percentage else None,
            sampleValues=[str(v['value']) for v in self.top_values[:5]] if self.top_values else None,
        )
        
        # Add numeric stats
        if self.min_value is not None:
            profile.min = str(self.min_value)
        if self.max_value is not None:
            profile.max = str(self.max_value)
        if self.mean is not None:
            profile.mean = str(self.mean)
        if self.median is not None:
            profile.median = str(self.median)
        if self.std_dev is not None:
            profile.stdev = str(self.std_dev)
        
        # Add quantiles
        if self.quantiles:
            profile.quantiles = [
                QuantileClass(quantile=str(q), value=str(v))
                for q, v in self.quantiles.items()
            ]
        
        return profile


@dataclass
class DatasetProfile:
    """Complete profile for a dataset."""
    dataset_name: str
    timestamp: datetime
    
    # Dataset-level stats
    row_count: int = 0
    column_count: int = 0
    size_bytes: int = 0
    
    # Column profiles
    columns: List[ColumnProfile] = field(default_factory=list)
    
    # Custom properties
    custom_properties: Dict[str, str] = field(default_factory=dict)
    
    def summary(self) -> str:
        """Generate summary string."""
        lines = [
            f"Profile: {self.dataset_name}",
            f"Timestamp: {self.timestamp.isoformat()}",
            f"Rows: {self.row_count:,}",
            f"Columns: {self.column_count}",
            "",
            "Column Stats:",
        ]
        for col in self.columns:
            null_pct = f"{col.null_percentage:.1f}%" if col.null_percentage else "0%"
            if col.type in ('int64', 'float64', 'numeric'):
                stats = f"range=[{col.min_value}, {col.max_value}], mean={col.mean:.2f}"
            else:
                stats = f"unique={col.unique_count}"
            lines.append(f"  {col.name}: nulls={null_pct}, {stats}")
        
        return "\n".join(lines)


class DatasetProfiler:
    """
    Generates profiles for datasets and emits to DataHub.
    
    Example:
        >>> profiler = DatasetProfiler()
        >>> 
        >>> # Generate profile
        >>> profile = profiler.profile_dataframe(df, "positions.csv")
        >>> print(profile.summary())
        >>> 
        >>> # Emit to DataHub
        >>> profiler.emit_profile(profile)
    """
    
    def __init__(self, gms_url: str = "http://localhost:8080", platform: str = "file"):
        self.gms_url = gms_url
        self.platform = platform
        self._emitter = None
    
    @property
    def emitter(self) -> DatahubRestEmitter:
        if self._emitter is None:
            self._emitter = DatahubRestEmitter(self.gms_url)
        return self._emitter
    
    def profile_dataframe(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        sample_size: int = None,
        top_n_values: int = 10,
    ) -> DatasetProfile:
        """
        Generate a complete profile for a DataFrame.
        
        Args:
            df: DataFrame to profile
            dataset_name: Name of the dataset
            sample_size: If set, sample the data for profiling (for large datasets)
            top_n_values: Number of top values to capture for categorical columns
        
        Returns:
            DatasetProfile with all statistics
        """
        if sample_size and len(df) > sample_size:
            df_sample = df.sample(n=sample_size, random_state=42)
        else:
            df_sample = df
        
        # Dataset-level stats
        row_count = len(df)
        column_count = len(df.columns)
        size_bytes = int(df.memory_usage(deep=True).sum())  # Convert numpy int64 to int
        
        # Profile each column
        columns = []
        for col_name in df.columns:
            col_profile = self._profile_column(
                df_sample, col_name, row_count, top_n_values
            )
            columns.append(col_profile)
        
        return DatasetProfile(
            dataset_name=dataset_name,
            timestamp=datetime.now(),
            row_count=row_count,
            column_count=column_count,
            size_bytes=size_bytes,
            columns=columns,
            custom_properties={
                "profiled_at": datetime.now().isoformat(),
                "profiler_version": "1.0",
            },
        )
    
    def _profile_column(
        self,
        df: pd.DataFrame,
        col_name: str,
        total_rows: int,
        top_n: int,
    ) -> ColumnProfile:
        """Profile a single column."""
        series = df[col_name]
        dtype = str(series.dtype)
        
        # Basic counts
        null_count = series.isna().sum()
        null_pct = 100 * null_count / total_rows if total_rows > 0 else 0
        unique_count = series.nunique()
        unique_pct = 100 * unique_count / total_rows if total_rows > 0 else 0
        
        profile = ColumnProfile(
            name=col_name,
            type=dtype,
            row_count=total_rows,
            null_count=int(null_count),
            null_percentage=null_pct,
            unique_count=int(unique_count),
            unique_percentage=unique_pct,
        )
        
        # Numeric columns
        if pd.api.types.is_numeric_dtype(series):
            non_null = series.dropna()
            if len(non_null) > 0:
                profile.min_value = float(non_null.min())
                profile.max_value = float(non_null.max())
                profile.mean = float(non_null.mean())
                profile.median = float(non_null.median())
                profile.std_dev = float(non_null.std())
                
                # Quantiles
                quantiles = non_null.quantile([0.25, 0.5, 0.75, 0.9, 0.95, 0.99])
                profile.quantiles = {
                    "0.25": float(quantiles[0.25]),
                    "0.5": float(quantiles[0.5]),
                    "0.75": float(quantiles[0.75]),
                    "0.9": float(quantiles[0.9]),
                    "0.95": float(quantiles[0.95]),
                    "0.99": float(quantiles[0.99]),
                }
        
        # String columns
        elif pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series):
            non_null = series.dropna().astype(str)
            if len(non_null) > 0:
                lengths = non_null.str.len()
                profile.min_length = int(lengths.min())
                profile.max_length = int(lengths.max())
                profile.avg_length = float(lengths.mean())
        
        # Top values (for all types)
        value_counts = series.value_counts().head(top_n)
        profile.top_values = [
            {"value": str(val), "count": int(count), "percentage": 100 * count / total_rows}
            for val, count in value_counts.items()
        ]
        
        return profile
    
    def emit_profile(
        self,
        profile: DatasetProfile,
        env: str = "PROD",
    ) -> None:
        """
        Emit profile to DataHub.
        
        Args:
            profile: DatasetProfile to emit
            env: Environment (PROD, DEV, etc.)
        """
        dataset_urn = str(DatasetUrn(
            platform=self.platform,
            name=profile.dataset_name,
            env=env,
        ))
        
        # Create field profiles
        field_profiles = [col.to_datahub() for col in profile.columns]
        
        # Create dataset profile
        profile_aspect = DatasetProfileClass(
            timestampMillis=int(profile.timestamp.timestamp() * 1000),
            rowCount=profile.row_count,
            columnCount=profile.column_count,
            sizeInBytes=profile.size_bytes,
            fieldProfiles=field_profiles,
        )
        
        # Emit
        mcp = MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=profile_aspect,
        )
        
        self.emitter.emit(mcp)
        print(f"[DataHub SDK] Emitted profile for {profile.dataset_name}: {profile.row_count:,} rows, {profile.column_count} columns")
    
    def profile_and_emit(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        env: str = "PROD",
        **kwargs,
    ) -> DatasetProfile:
        """
        Profile a DataFrame and emit to DataHub in one call.
        
        Args:
            df: DataFrame to profile
            dataset_name: Name of the dataset
            env: Environment
            **kwargs: Additional arguments for profile_dataframe
        
        Returns:
            DatasetProfile
        """
        profile = self.profile_dataframe(df, dataset_name, **kwargs)
        self.emit_profile(profile, env)
        return profile


class ProfileHistory:
    """
    Tracks profile history for trend analysis.
    
    DataHub automatically keeps history, but this provides
    local tracking for comparison across runs.
    """
    
    def __init__(self, history_file: str = "profile_history.json"):
        self.history_file = history_file
        self._history: Dict[str, List[Dict]] = {}
    
    def record(self, profile: DatasetProfile) -> None:
        """Record a profile in history."""
        key = profile.dataset_name
        if key not in self._history:
            self._history[key] = []
        
        self._history[key].append({
            "timestamp": profile.timestamp.isoformat(),
            "row_count": profile.row_count,
            "column_count": profile.column_count,
            "size_bytes": profile.size_bytes,
            "null_counts": {
                col.name: col.null_count 
                for col in profile.columns
            },
        })
    
    def get_trend(self, dataset_name: str, metric: str = "row_count") -> List[Dict]:
        """Get trend data for a dataset metric."""
        history = self._history.get(dataset_name, [])
        return [
            {"timestamp": h["timestamp"], "value": h.get(metric)}
            for h in history
        ]
    
    def compare_to_previous(
        self,
        profile: DatasetProfile,
    ) -> Dict[str, Any]:
        """Compare current profile to previous."""
        history = self._history.get(profile.dataset_name, [])
        if len(history) < 2:
            return {"comparison": "No previous profile"}
        
        prev = history[-2]
        return {
            "row_count_change": profile.row_count - prev["row_count"],
            "row_count_pct_change": (
                100 * (profile.row_count - prev["row_count"]) / prev["row_count"]
                if prev["row_count"] > 0 else 0
            ),
            "previous_timestamp": prev["timestamp"],
        }


# Convenience function
def profile_dataset(
    df: pd.DataFrame,
    name: str,
    emit: bool = True,
) -> DatasetProfile:
    """
    Quick profile and optionally emit to DataHub.
    
    Example:
        >>> profile = profile_dataset(df, "positions.csv")
        >>> print(f"Rows: {profile.row_count}")
    """
    profiler = DatasetProfiler()
    profile = profiler.profile_dataframe(df, name)
    if emit:
        profiler.emit_profile(profile)
    return profile
