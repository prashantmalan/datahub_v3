"""
BCBS 239 Data Quality Framework.

Implements data quality dimensions as required by Basel Committee on Banking Supervision
principles for effective risk data aggregation and risk reporting (BCBS 239).

Key Dimensions:
- Accuracy: Data correctly represents reality
- Completeness: All required data is present
- Consistency: Data is consistent across sources/time
- Timeliness: Data is available when needed
- Uniqueness: No duplicate records
- Validity: Data conforms to business rules
- Conformity: Data adheres to standards/formats
"""
import pandas as pd
import numpy as np
import re
from typing import List, Dict, Optional, Any, Callable, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path


class DQDimension(str, Enum):
    """BCBS 239 Data Quality Dimensions."""
    ACCURACY = "accuracy"
    COMPLETENESS = "completeness"
    CONSISTENCY = "consistency"
    TIMELINESS = "timeliness"
    UNIQUENESS = "uniqueness"
    VALIDITY = "validity"
    CONFORMITY = "conformity"


class Severity(str, Enum):
    """Severity levels for DQ issues."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


@dataclass
class DQResult:
    """Result of a data quality check."""
    rule_id: str
    dimension: DQDimension
    passed: bool
    score: float  # 0-100
    message: str
    severity: Severity
    column: Optional[str] = None
    failed_count: int = 0
    total_count: int = 0
    sample_failures: List[Any] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "dimension": self.dimension.value,
            "passed": self.passed,
            "score": self.score,
            "message": self.message,
            "severity": self.severity.value,
            "column": self.column,
            "failed_count": self.failed_count,
            "total_count": self.total_count,
        }


@dataclass
class DQReport:
    """Complete DQ report for a dataset."""
    dataset: str
    timestamp: datetime
    results: List[DQResult]
    overall_score: float = 0.0
    dimension_scores: Dict[str, float] = field(default_factory=dict)
    
    def __post_init__(self):
        self._calculate_scores()
    
    def _calculate_scores(self):
        if not self.results:
            return
        
        # Overall score (weighted by severity)
        severity_weights = {
            Severity.CRITICAL: 4,
            Severity.HIGH: 3,
            Severity.MEDIUM: 2,
            Severity.LOW: 1,
            Severity.INFO: 0.5,
        }
        
        total_weight = sum(severity_weights[r.severity] for r in self.results)
        if total_weight > 0:
            weighted_score = sum(
                r.score * severity_weights[r.severity] 
                for r in self.results
            )
            self.overall_score = weighted_score / total_weight
        
        # Dimension scores
        for dim in DQDimension:
            dim_results = [r for r in self.results if r.dimension == dim]
            if dim_results:
                self.dimension_scores[dim.value] = np.mean([r.score for r in dim_results])
    
    @property
    def passed(self) -> bool:
        """Check if all critical rules passed."""
        return all(
            r.passed for r in self.results 
            if r.severity == Severity.CRITICAL
        )
    
    def summary(self) -> str:
        """Generate summary string."""
        lines = [
            f"DQ Report: {self.dataset}",
            f"Timestamp: {self.timestamp.isoformat()}",
            f"Overall Score: {self.overall_score:.1f}%",
            f"Status: {'PASSED' if self.passed else 'FAILED'}",
            "",
            "By Dimension:",
        ]
        for dim, score in self.dimension_scores.items():
            lines.append(f"  {dim}: {score:.1f}%")
        
        lines.extend([
            "",
            f"Checks: {len(self.results)}",
            f"Passed: {sum(1 for r in self.results if r.passed)}",
            f"Failed: {sum(1 for r in self.results if not r.passed)}",
        ])
        
        return "\n".join(lines)


class DataQualityChecker:
    """
    BCBS 239 compliant data quality checker.
    
    Example:
        >>> checker = DataQualityChecker()
        >>> 
        >>> # Run all checks on a DataFrame
        >>> report = checker.check_dataframe(
        ...     df=positions_df,
        ...     dataset_name="positions.csv",
        ... )
        >>> 
        >>> print(report.summary())
        >>> 
        >>> # Or run specific checks
        >>> result = checker.check_completeness(df, "security_id")
        >>> result = checker.check_uniqueness(df, "position_id")
    """
    
    def __init__(self, rules_file: Optional[str] = None):
        self.rules_file = rules_file
        self._custom_rules: Dict[str, Callable] = {}
    
    # =========================================================================
    # COMPLETENESS CHECKS
    # =========================================================================
    
    def check_not_null(
        self,
        df: pd.DataFrame,
        column: str,
        rule_id: str = None,
        severity: Severity = Severity.HIGH,
    ) -> DQResult:
        """Check that a column has no null values."""
        total = len(df)
        null_count = df[column].isna().sum()
        score = 100 * (1 - null_count / total) if total > 0 else 100
        
        return DQResult(
            rule_id=rule_id or f"not_null_{column}",
            dimension=DQDimension.COMPLETENESS,
            passed=null_count == 0,
            score=score,
            message=f"Column '{column}' has {null_count} null values ({score:.1f}% complete)",
            severity=severity,
            column=column,
            failed_count=int(null_count),
            total_count=total,
            sample_failures=df[df[column].isna()].head(5).index.tolist(),
        )
    
    def check_not_empty(
        self,
        df: pd.DataFrame,
        column: str,
        rule_id: str = None,
        severity: Severity = Severity.MEDIUM,
    ) -> DQResult:
        """Check that a string column has no empty values."""
        total = len(df)
        # Handle both null and empty string
        empty_count = df[column].isna().sum() + (df[column].astype(str).str.strip() == '').sum()
        score = 100 * (1 - empty_count / total) if total > 0 else 100
        
        return DQResult(
            rule_id=rule_id or f"not_empty_{column}",
            dimension=DQDimension.COMPLETENESS,
            passed=empty_count == 0,
            score=score,
            message=f"Column '{column}' has {empty_count} empty values",
            severity=severity,
            column=column,
            failed_count=int(empty_count),
            total_count=total,
        )
    
    def check_required_columns(
        self,
        df: pd.DataFrame,
        required: List[str],
        rule_id: str = None,
        severity: Severity = Severity.CRITICAL,
    ) -> DQResult:
        """Check that all required columns exist."""
        missing = [col for col in required if col not in df.columns]
        score = 100 * (1 - len(missing) / len(required)) if required else 100
        
        return DQResult(
            rule_id=rule_id or "required_columns",
            dimension=DQDimension.COMPLETENESS,
            passed=len(missing) == 0,
            score=score,
            message=f"Missing columns: {missing}" if missing else "All required columns present",
            severity=severity,
            failed_count=len(missing),
            total_count=len(required),
        )
    
    def check_row_count(
        self,
        df: pd.DataFrame,
        min_rows: int = 1,
        max_rows: int = None,
        rule_id: str = None,
        severity: Severity = Severity.HIGH,
    ) -> DQResult:
        """Check that row count is within expected range."""
        count = len(df)
        passed = count >= min_rows
        if max_rows and passed:
            passed = count <= max_rows
        
        if max_rows:
            msg = f"Row count {count} (expected {min_rows}-{max_rows})"
        else:
            msg = f"Row count {count} (minimum {min_rows})"
        
        return DQResult(
            rule_id=rule_id or "row_count",
            dimension=DQDimension.COMPLETENESS,
            passed=passed,
            score=100 if passed else 0,
            message=msg,
            severity=severity,
            total_count=count,
        )
    
    # =========================================================================
    # UNIQUENESS CHECKS
    # =========================================================================
    
    def check_unique(
        self,
        df: pd.DataFrame,
        column: str,
        rule_id: str = None,
        severity: Severity = Severity.HIGH,
    ) -> DQResult:
        """Check that a column has all unique values."""
        total = len(df)
        dup_count = total - df[column].nunique()
        score = 100 * (1 - dup_count / total) if total > 0 else 100
        
        duplicates = df[df[column].duplicated(keep=False)][column].head(5).tolist()
        
        return DQResult(
            rule_id=rule_id or f"unique_{column}",
            dimension=DQDimension.UNIQUENESS,
            passed=dup_count == 0,
            score=score,
            message=f"Column '{column}' has {dup_count} duplicate values",
            severity=severity,
            column=column,
            failed_count=int(dup_count),
            total_count=total,
            sample_failures=duplicates,
        )
    
    def check_composite_unique(
        self,
        df: pd.DataFrame,
        columns: List[str],
        rule_id: str = None,
        severity: Severity = Severity.HIGH,
    ) -> DQResult:
        """Check that a combination of columns is unique."""
        total = len(df)
        dup_mask = df.duplicated(subset=columns, keep=False)
        dup_count = dup_mask.sum()
        score = 100 * (1 - dup_count / total) if total > 0 else 100
        
        return DQResult(
            rule_id=rule_id or f"composite_unique_{'-'.join(columns)}",
            dimension=DQDimension.UNIQUENESS,
            passed=dup_count == 0,
            score=score,
            message=f"Columns {columns} have {dup_count} duplicate combinations",
            severity=severity,
            column=",".join(columns),
            failed_count=int(dup_count),
            total_count=total,
        )
    
    # =========================================================================
    # VALIDITY CHECKS
    # =========================================================================
    
    def check_numeric_range(
        self,
        df: pd.DataFrame,
        column: str,
        min_val: float = None,
        max_val: float = None,
        rule_id: str = None,
        severity: Severity = Severity.MEDIUM,
    ) -> DQResult:
        """Check that numeric values are within a range."""
        series = pd.to_numeric(df[column], errors='coerce')
        valid = series.notna()
        
        if min_val is not None:
            valid &= series >= min_val
        if max_val is not None:
            valid &= series <= max_val
        
        total = len(df)
        failed_count = (~valid).sum()
        score = 100 * valid.sum() / total if total > 0 else 100
        
        range_str = ""
        if min_val is not None and max_val is not None:
            range_str = f"[{min_val}, {max_val}]"
        elif min_val is not None:
            range_str = f">= {min_val}"
        elif max_val is not None:
            range_str = f"<= {max_val}"
        
        return DQResult(
            rule_id=rule_id or f"range_{column}",
            dimension=DQDimension.VALIDITY,
            passed=failed_count == 0,
            score=score,
            message=f"Column '{column}' has {failed_count} values outside range {range_str}",
            severity=severity,
            column=column,
            failed_count=int(failed_count),
            total_count=total,
        )
    
    def check_positive(
        self,
        df: pd.DataFrame,
        column: str,
        rule_id: str = None,
        severity: Severity = Severity.MEDIUM,
    ) -> DQResult:
        """Check that a numeric column has all positive values."""
        return self.check_numeric_range(
            df, column, 
            min_val=0, 
            rule_id=rule_id or f"positive_{column}",
            severity=severity,
        )
    
    def check_allowed_values(
        self,
        df: pd.DataFrame,
        column: str,
        allowed: List[Any],
        rule_id: str = None,
        severity: Severity = Severity.MEDIUM,
    ) -> DQResult:
        """Check that values are in an allowed set."""
        total = len(df)
        invalid = ~df[column].isin(allowed)
        failed_count = invalid.sum()
        score = 100 * (1 - failed_count / total) if total > 0 else 100
        
        invalid_values = df[invalid][column].unique()[:5].tolist()
        
        return DQResult(
            rule_id=rule_id or f"allowed_{column}",
            dimension=DQDimension.VALIDITY,
            passed=failed_count == 0,
            score=score,
            message=f"Column '{column}' has {failed_count} invalid values: {invalid_values}",
            severity=severity,
            column=column,
            failed_count=int(failed_count),
            total_count=total,
            sample_failures=invalid_values,
        )
    
    def check_date_valid(
        self,
        df: pd.DataFrame,
        column: str,
        rule_id: str = None,
        severity: Severity = Severity.MEDIUM,
    ) -> DQResult:
        """Check that a column contains valid dates."""
        total = len(df)
        parsed = pd.to_datetime(df[column], errors='coerce')
        invalid_count = parsed.isna().sum() - df[column].isna().sum()  # Exclude original nulls
        invalid_count = max(0, invalid_count)
        score = 100 * (1 - invalid_count / total) if total > 0 else 100
        
        return DQResult(
            rule_id=rule_id or f"date_valid_{column}",
            dimension=DQDimension.VALIDITY,
            passed=invalid_count == 0,
            score=score,
            message=f"Column '{column}' has {invalid_count} invalid dates",
            severity=severity,
            column=column,
            failed_count=int(invalid_count),
            total_count=total,
        )
    
    def check_no_future_dates(
        self,
        df: pd.DataFrame,
        column: str,
        rule_id: str = None,
        severity: Severity = Severity.MEDIUM,
    ) -> DQResult:
        """Check that dates are not in the future."""
        total = len(df)
        dates = pd.to_datetime(df[column], errors='coerce')
        future_count = (dates > pd.Timestamp.now()).sum()
        score = 100 * (1 - future_count / total) if total > 0 else 100
        
        return DQResult(
            rule_id=rule_id or f"no_future_{column}",
            dimension=DQDimension.VALIDITY,
            passed=future_count == 0,
            score=score,
            message=f"Column '{column}' has {future_count} future dates",
            severity=severity,
            column=column,
            failed_count=int(future_count),
            total_count=total,
        )
    
    # =========================================================================
    # CONFORMITY CHECKS
    # =========================================================================
    
    def check_regex(
        self,
        df: pd.DataFrame,
        column: str,
        pattern: str,
        rule_id: str = None,
        severity: Severity = Severity.MEDIUM,
    ) -> DQResult:
        """Check that values match a regex pattern."""
        total = len(df)
        matches = df[column].astype(str).str.match(pattern, na=False)
        failed_count = (~matches).sum()
        score = 100 * matches.sum() / total if total > 0 else 100
        
        return DQResult(
            rule_id=rule_id or f"regex_{column}",
            dimension=DQDimension.CONFORMITY,
            passed=failed_count == 0,
            score=score,
            message=f"Column '{column}' has {failed_count} values not matching pattern",
            severity=severity,
            column=column,
            failed_count=int(failed_count),
            total_count=total,
        )
    
    def check_isin_format(
        self,
        df: pd.DataFrame,
        column: str,
        rule_id: str = None,
        severity: Severity = Severity.HIGH,
    ) -> DQResult:
        """Check ISO 6166 ISIN format (2 letters + 10 alphanumeric)."""
        return self.check_regex(
            df, column,
            pattern=r'^[A-Z]{2}[A-Z0-9]{10}$',
            rule_id=rule_id or f"isin_format_{column}",
            severity=severity,
        )
    
    def check_lei_format(
        self,
        df: pd.DataFrame,
        column: str,
        rule_id: str = None,
        severity: Severity = Severity.HIGH,
    ) -> DQResult:
        """Check Legal Entity Identifier format (20 alphanumeric)."""
        return self.check_regex(
            df, column,
            pattern=r'^[A-Z0-9]{20}$',
            rule_id=rule_id or f"lei_format_{column}",
            severity=severity,
        )
    
    def check_email_format(
        self,
        df: pd.DataFrame,
        column: str,
        rule_id: str = None,
        severity: Severity = Severity.LOW,
    ) -> DQResult:
        """Check email format."""
        return self.check_regex(
            df, column,
            pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
            rule_id=rule_id or f"email_format_{column}",
            severity=severity,
        )
    
    # =========================================================================
    # ACCURACY CHECKS
    # =========================================================================
    
    def check_statistical_outliers(
        self,
        df: pd.DataFrame,
        column: str,
        z_threshold: float = 3.0,
        rule_id: str = None,
        severity: Severity = Severity.MEDIUM,
    ) -> DQResult:
        """Check for statistical outliers using z-score."""
        series = pd.to_numeric(df[column], errors='coerce')
        mean = series.mean()
        std = series.std()
        
        if std == 0:
            outliers = 0
        else:
            z_scores = np.abs((series - mean) / std)
            outliers = (z_scores > z_threshold).sum()
        
        total = len(df)
        score = 100 * (1 - outliers / total) if total > 0 else 100
        
        return DQResult(
            rule_id=rule_id or f"outliers_{column}",
            dimension=DQDimension.ACCURACY,
            passed=outliers == 0,
            score=score,
            message=f"Column '{column}' has {outliers} statistical outliers (z > {z_threshold})",
            severity=severity,
            column=column,
            failed_count=int(outliers),
            total_count=total,
        )
    
    def check_value_change_rate(
        self,
        df: pd.DataFrame,
        column: str,
        max_change_pct: float = 50.0,
        baseline_df: pd.DataFrame = None,
        rule_id: str = None,
        severity: Severity = Severity.MEDIUM,
    ) -> DQResult:
        """Check that values haven't changed too much from baseline."""
        if baseline_df is None:
            # Use rolling comparison within the dataframe
            series = pd.to_numeric(df[column], errors='coerce')
            pct_change = series.pct_change().abs() * 100
            violations = (pct_change > max_change_pct).sum()
        else:
            # Compare with baseline
            current_mean = df[column].mean()
            baseline_mean = baseline_df[column].mean()
            if baseline_mean != 0:
                change = abs((current_mean - baseline_mean) / baseline_mean) * 100
                violations = 1 if change > max_change_pct else 0
            else:
                violations = 0
        
        total = len(df)
        score = 100 * (1 - violations / total) if total > 0 else 100
        
        return DQResult(
            rule_id=rule_id or f"change_rate_{column}",
            dimension=DQDimension.ACCURACY,
            passed=violations == 0,
            score=score,
            message=f"Column '{column}' has {violations} values with >{max_change_pct}% change",
            severity=severity,
            column=column,
            failed_count=int(violations),
            total_count=total,
        )
    
    # =========================================================================
    # CONSISTENCY CHECKS
    # =========================================================================
    
    def check_cross_column_consistency(
        self,
        df: pd.DataFrame,
        condition: str,
        rule_id: str = None,
        severity: Severity = Severity.HIGH,
    ) -> DQResult:
        """Check cross-column consistency using a condition expression."""
        try:
            valid = df.eval(condition)
            failed_count = (~valid).sum()
        except Exception as e:
            return DQResult(
                rule_id=rule_id or "consistency_check",
                dimension=DQDimension.CONSISTENCY,
                passed=False,
                score=0,
                message=f"Error evaluating condition: {e}",
                severity=severity,
            )
        
        total = len(df)
        score = 100 * valid.sum() / total if total > 0 else 100
        
        return DQResult(
            rule_id=rule_id or "consistency_check",
            dimension=DQDimension.CONSISTENCY,
            passed=failed_count == 0,
            score=score,
            message=f"Cross-column check '{condition}' failed for {failed_count} rows",
            severity=severity,
            failed_count=int(failed_count),
            total_count=total,
        )
    
    def check_referential_integrity(
        self,
        df: pd.DataFrame,
        column: str,
        reference_df: pd.DataFrame,
        reference_column: str,
        rule_id: str = None,
        severity: Severity = Severity.HIGH,
    ) -> DQResult:
        """Check that values exist in a reference dataset."""
        total = len(df)
        valid_values = set(reference_df[reference_column].dropna())
        invalid = ~df[column].isin(valid_values) & df[column].notna()
        failed_count = invalid.sum()
        score = 100 * (1 - failed_count / total) if total > 0 else 100
        
        missing_refs = df[invalid][column].unique()[:5].tolist()
        
        return DQResult(
            rule_id=rule_id or f"ref_integrity_{column}",
            dimension=DQDimension.CONSISTENCY,
            passed=failed_count == 0,
            score=score,
            message=f"Column '{column}' has {failed_count} values missing from reference",
            severity=severity,
            column=column,
            failed_count=int(failed_count),
            total_count=total,
            sample_failures=missing_refs,
        )
    
    # =========================================================================
    # TIMELINESS CHECKS
    # =========================================================================
    
    def check_freshness(
        self,
        max_age_hours: float,
        file_modified: datetime = None,
        rule_id: str = None,
        severity: Severity = Severity.HIGH,
    ) -> DQResult:
        """Check that data is not too old."""
        if file_modified is None:
            file_modified = datetime.now()
        
        age = datetime.now() - file_modified
        age_hours = age.total_seconds() / 3600
        passed = age_hours <= max_age_hours
        score = 100 if passed else max(0, 100 - (age_hours - max_age_hours) * 10)
        
        return DQResult(
            rule_id=rule_id or "freshness",
            dimension=DQDimension.TIMELINESS,
            passed=passed,
            score=score,
            message=f"Data is {age_hours:.1f} hours old (max: {max_age_hours}h)",
            severity=severity,
        )
    
    def check_sla_compliance(
        self,
        actual_time: datetime,
        sla_time: str,  # HH:MM format
        rule_id: str = None,
        severity: Severity = Severity.HIGH,
    ) -> DQResult:
        """Check that data was loaded before SLA time."""
        sla_parts = sla_time.split(":")
        sla_dt = actual_time.replace(
            hour=int(sla_parts[0]), 
            minute=int(sla_parts[1]),
            second=0,
            microsecond=0,
        )
        
        passed = actual_time <= sla_dt
        minutes_diff = (actual_time - sla_dt).total_seconds() / 60
        
        return DQResult(
            rule_id=rule_id or "sla_compliance",
            dimension=DQDimension.TIMELINESS,
            passed=passed,
            score=100 if passed else max(0, 100 - abs(minutes_diff)),
            message=f"Loaded at {actual_time.strftime('%H:%M')} (SLA: {sla_time})",
            severity=severity,
        )
    
    # =========================================================================
    # COMPREHENSIVE CHECK
    # =========================================================================
    
    def run_standard_checks(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        id_columns: List[str] = None,
        date_columns: List[str] = None,
        numeric_columns: List[str] = None,
        required_columns: List[str] = None,
    ) -> DQReport:
        """
        Run a standard set of DQ checks on a DataFrame.
        
        Args:
            df: DataFrame to check
            dataset_name: Name of the dataset
            id_columns: Columns that should be unique
            date_columns: Columns containing dates
            numeric_columns: Columns that should be numeric
            required_columns: Columns that must exist
        
        Returns:
            DQReport with all check results
        """
        results = []
        
        # Infer column types if not provided
        if id_columns is None:
            id_columns = [c for c in df.columns if c.endswith('_id') or c == 'id']
        if date_columns is None:
            date_columns = [c for c in df.columns if 'date' in c.lower() or 'time' in c.lower()]
        if numeric_columns is None:
            numeric_columns = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Required columns check
        if required_columns:
            results.append(self.check_required_columns(df, required_columns))
        
        # Row count check
        results.append(self.check_row_count(df, min_rows=1))
        
        # Completeness checks for all columns
        for col in df.columns:
            results.append(self.check_not_null(
                df, col, 
                severity=Severity.CRITICAL if col in (id_columns or []) else Severity.MEDIUM,
            ))
        
        # Uniqueness checks for ID columns
        for col in (id_columns or []):
            if col in df.columns:
                results.append(self.check_unique(df, col, severity=Severity.CRITICAL))
        
        # Date validity checks
        for col in (date_columns or []):
            if col in df.columns:
                results.append(self.check_date_valid(df, col))
                results.append(self.check_no_future_dates(df, col))
        
        # Numeric checks
        for col in (numeric_columns or []):
            if col in df.columns:
                results.append(self.check_statistical_outliers(df, col, z_threshold=4.0))
        
        return DQReport(
            dataset=dataset_name,
            timestamp=datetime.now(),
            results=results,
        )
    
    def load_rules_from_csv(self, csv_path: str) -> pd.DataFrame:
        """Load DQ rules from CSV configuration file."""
        return pd.read_csv(csv_path)
    
    def run_rules_from_config(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        rules_df: pd.DataFrame,
    ) -> DQReport:
        """
        Run DQ rules defined in a configuration DataFrame.
        
        The rules_df should have columns:
        - rule_id, dataset_pattern, column, dimension, rule_type, threshold, severity
        """
        import fnmatch
        
        # Filter rules for this dataset
        matching_rules = rules_df[
            rules_df['dataset_pattern'].apply(
                lambda p: fnmatch.fnmatch(dataset_name, p)
            )
        ]
        
        results = []
        for _, rule in matching_rules.iterrows():
            result = self._execute_rule(df, rule)
            if result:
                results.append(result)
        
        return DQReport(
            dataset=dataset_name,
            timestamp=datetime.now(),
            results=results,
        )
    
    def _execute_rule(self, df: pd.DataFrame, rule: pd.Series) -> Optional[DQResult]:
        """Execute a single rule from config."""
        rule_type = rule['rule_type']
        column = rule.get('column', '*')
        severity = Severity(rule.get('severity', 'medium').lower())
        rule_id = rule['rule_id']
        
        # Skip if column doesn't exist (unless column is *)
        if column != '*' and column not in df.columns:
            # Check if it's a pattern
            if not any(col.endswith(column.replace('*', '')) for col in df.columns):
                return None
        
        try:
            if rule_type == 'not_null':
                if column == '*':
                    # Check all columns
                    total_nulls = df.isna().sum().sum()
                    total_cells = df.size
                    score = 100 * (1 - total_nulls / total_cells) if total_cells > 0 else 100
                    return DQResult(
                        rule_id=rule_id,
                        dimension=DQDimension.COMPLETENESS,
                        passed=total_nulls == 0,
                        score=score,
                        message=f"Dataset has {total_nulls} null values across all columns",
                        severity=severity,
                        failed_count=int(total_nulls),
                        total_count=int(total_cells),
                    )
                return self.check_not_null(df, column, rule_id, severity)
            
            elif rule_type == 'unique':
                return self.check_unique(df, column, rule_id, severity)
            
            elif rule_type == 'positive':
                return self.check_positive(df, column, rule_id, severity)
            
            elif rule_type == 'date_format':
                return self.check_date_valid(df, column, rule_id, severity)
            
            elif rule_type == 'isin_format':
                return self.check_isin_format(df, column, rule_id, severity)
            
            elif rule_type == 'lei_format':
                return self.check_lei_format(df, column, rule_id, severity)
            
            elif rule_type == 'row_count':
                return self.check_row_count(df, min_rows=1, rule_id=rule_id, severity=severity)
            
        except Exception as e:
            return DQResult(
                rule_id=rule_id,
                dimension=DQDimension(rule.get('dimension', 'validity')),
                passed=False,
                score=0,
                message=f"Error executing rule: {e}",
                severity=severity,
            )
        
        return None


# Convenience function for quick checks
def run_dq_checks(
    df: pd.DataFrame,
    dataset_name: str,
    **kwargs,
) -> DQReport:
    """
    Run standard DQ checks on a DataFrame.
    
    Example:
        >>> report = run_dq_checks(df, "positions.csv")
        >>> print(report.summary())
    """
    checker = DataQualityChecker()
    return checker.run_standard_checks(df, dataset_name, **kwargs)
