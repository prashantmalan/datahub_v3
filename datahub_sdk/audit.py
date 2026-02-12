"""
Audit Logging System for DataHub SDK.

Provides comprehensive audit trail of all metadata operations
with history tracking for compliance and debugging.

Features:
- All operations logged with timestamps
- User/system attribution
- Before/after state tracking
- Persistent storage (CSV/JSON)
- Query capabilities
"""
import os
import json
import csv
import numpy as np
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import threading


class AuditAction(str, Enum):
    """Types of auditable actions."""
    
    # Dataset operations
    DATASET_REGISTERED = "dataset.registered"
    DATASET_UPDATED = "dataset.updated"
    DATASET_DELETED = "dataset.deleted"
    DATASET_PROFILED = "dataset.profiled"
    
    # Lineage operations
    LINEAGE_CREATED = "lineage.created"
    LINEAGE_DELETED = "lineage.deleted"
    
    # Governance operations
    TAG_APPLIED = "tag.applied"
    TAG_REMOVED = "tag.removed"
    OWNER_ASSIGNED = "owner.assigned"
    OWNER_REMOVED = "owner.removed"
    DOMAIN_ASSIGNED = "domain.assigned"
    DOMAIN_CREATED = "domain.created"
    GLOSSARY_TERM_CREATED = "glossary.term_created"
    GLOSSARY_TERM_LINKED = "glossary.term_linked"
    
    # Data quality operations
    ASSERTION_EMITTED = "assertion.emitted"
    ASSERTION_PASSED = "assertion.passed"
    ASSERTION_FAILED = "assertion.failed"
    DQ_REPORT_GENERATED = "dq.report_generated"
    
    # Pipeline operations
    PIPELINE_STARTED = "pipeline.started"
    PIPELINE_COMPLETED = "pipeline.completed"
    PIPELINE_FAILED = "pipeline.failed"
    STEP_STARTED = "step.started"
    STEP_COMPLETED = "step.completed"
    
    # Data operations
    DATA_INSERTED = "data.inserted"
    DATA_UPDATED = "data.updated"
    DATA_DELETED = "data.deleted"
    
    # System operations
    CONNECTION_OPENED = "system.connection_opened"
    CONNECTION_CLOSED = "system.connection_closed"
    CONFIG_LOADED = "system.config_loaded"
    ERROR_OCCURRED = "system.error"


@dataclass
class AuditEntry:
    """A single audit log entry."""
    
    # Required fields
    timestamp: datetime
    action: AuditAction
    entity_type: str  # dataset, pipeline, domain, etc.
    entity_id: str    # Name or URN of the entity
    
    # Optional fields
    run_id: Optional[str] = None
    user: Optional[str] = None
    system: Optional[str] = None
    
    # Operation details
    details: Dict[str, Any] = field(default_factory=dict)
    before_state: Dict[str, Any] = field(default_factory=dict)
    after_state: Dict[str, Any] = field(default_factory=dict)
    
    # Result
    success: bool = True
    error_message: Optional[str] = None
    
    # Tracking
    duration_ms: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        def serialize(obj):
            """Convert numpy types to Python native types."""
            if isinstance(obj, dict):
                return {k: serialize(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [serialize(v) for v in obj]
            elif isinstance(obj, (np.integer, np.int64, np.int32)):
                return int(obj)
            elif isinstance(obj, (np.floating, np.float64, np.float32)):
                return float(obj)
            elif isinstance(obj, (np.bool_, bool)):
                return bool(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            return obj
        
        return {
            "timestamp": self.timestamp.isoformat(),
            "action": self.action.value,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "run_id": self.run_id,
            "user": self.user,
            "system": self.system,
            "details": json.dumps(serialize(self.details)) if self.details else None,
            "before_state": json.dumps(serialize(self.before_state)) if self.before_state else None,
            "after_state": json.dumps(serialize(self.after_state)) if self.after_state else None,
            "success": self.success,
            "error_message": self.error_message,
            "duration_ms": self.duration_ms,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditEntry":
        """Create from dictionary."""
        return cls(
            timestamp=datetime.fromisoformat(data["timestamp"]),
            action=AuditAction(data["action"]),
            entity_type=data["entity_type"],
            entity_id=data["entity_id"],
            run_id=data.get("run_id"),
            user=data.get("user"),
            system=data.get("system"),
            details=json.loads(data["details"]) if data.get("details") else {},
            before_state=json.loads(data["before_state"]) if data.get("before_state") else {},
            after_state=json.loads(data["after_state"]) if data.get("after_state") else {},
            success=data.get("success", True),
            error_message=data.get("error_message"),
            duration_ms=data.get("duration_ms"),
        )
    
    def __str__(self) -> str:
        status = "✓" if self.success else "✗"
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}] {status} {self.action.value}: {self.entity_type}/{self.entity_id}"


class AuditLogger:
    """
    Audit logging system with persistent storage.
    
    Example:
        >>> audit = AuditLogger(log_dir="./audit_logs")
        >>> 
        >>> # Log an action
        >>> audit.log(
        ...     action=AuditAction.DATASET_REGISTERED,
        ...     entity_type="dataset",
        ...     entity_id="positions.csv",
        ...     details={"rows": 1000, "columns": 10},
        ... )
        >>> 
        >>> # Query history
        >>> history = audit.query(
        ...     entity_id="positions.csv",
        ...     since=datetime.now() - timedelta(days=7),
        ... )
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, *args, **kwargs):
        """Singleton pattern for global audit logger."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(
        self,
        log_dir: str = "./audit_logs",
        max_memory_entries: int = 10000,
        auto_flush: bool = True,
        flush_interval: int = 100,
    ):
        if hasattr(self, '_initialized'):
            return
        
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        self.max_memory_entries = max_memory_entries
        self.auto_flush = auto_flush
        self.flush_interval = flush_interval
        
        self._entries: List[AuditEntry] = []
        self._current_run_id: Optional[str] = None
        self._current_user: str = os.environ.get("USER", os.environ.get("USERNAME", "system"))
        self._system: str = "datahub_sdk"
        self._entry_count = 0
        
        self._initialized = True
    
    def set_context(
        self,
        run_id: str = None,
        user: str = None,
        system: str = None,
    ) -> None:
        """Set context for subsequent log entries."""
        if run_id is not None:
            self._current_run_id = run_id
        if user is not None:
            self._current_user = user
        if system is not None:
            self._system = system
    
    def clear_context(self) -> None:
        """Clear the current context."""
        self._current_run_id = None
    
    def log(
        self,
        action: AuditAction,
        entity_type: str,
        entity_id: str,
        details: Dict[str, Any] = None,
        before_state: Dict[str, Any] = None,
        after_state: Dict[str, Any] = None,
        success: bool = True,
        error_message: str = None,
        duration_ms: int = None,
    ) -> AuditEntry:
        """
        Log an audit entry.
        
        Args:
            action: Type of action performed
            entity_type: Type of entity (dataset, pipeline, etc.)
            entity_id: Identifier of the entity
            details: Additional operation details
            before_state: State before the operation
            after_state: State after the operation
            success: Whether the operation succeeded
            error_message: Error message if failed
            duration_ms: Duration in milliseconds
        
        Returns:
            The created AuditEntry
        """
        entry = AuditEntry(
            timestamp=datetime.now(),
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            run_id=self._current_run_id,
            user=self._current_user,
            system=self._system,
            details=details or {},
            before_state=before_state or {},
            after_state=after_state or {},
            success=success,
            error_message=error_message,
            duration_ms=duration_ms,
        )
        
        self._entries.append(entry)
        self._entry_count += 1
        
        # Auto-flush if needed
        if self.auto_flush and self._entry_count % self.flush_interval == 0:
            self.flush()
        
        # Trim memory if needed
        if len(self._entries) > self.max_memory_entries:
            self._entries = self._entries[-self.max_memory_entries:]
        
        return entry
    
    # Convenience methods for common actions
    def log_dataset_registered(
        self,
        dataset: str,
        row_count: int = None,
        column_count: int = None,
        **kwargs,
    ) -> AuditEntry:
        return self.log(
            action=AuditAction.DATASET_REGISTERED,
            entity_type="dataset",
            entity_id=dataset,
            details={"row_count": row_count, "column_count": column_count, **kwargs},
        )
    
    def log_lineage_created(
        self,
        sources: List[str],
        target: str,
        transformation: str = None,
    ) -> AuditEntry:
        return self.log(
            action=AuditAction.LINEAGE_CREATED,
            entity_type="lineage",
            entity_id=target,
            details={"sources": sources, "transformation": transformation},
        )
    
    def log_assertion(
        self,
        dataset: str,
        assertion_id: str,
        passed: bool,
        score: float = None,
        message: str = None,
    ) -> AuditEntry:
        return self.log(
            action=AuditAction.ASSERTION_PASSED if passed else AuditAction.ASSERTION_FAILED,
            entity_type="assertion",
            entity_id=f"{dataset}/{assertion_id}",
            details={"passed": passed, "score": score, "message": message},
            success=passed,
        )
    
    def log_pipeline_start(self, pipeline_name: str, run_id: str) -> AuditEntry:
        self.set_context(run_id=run_id)
        return self.log(
            action=AuditAction.PIPELINE_STARTED,
            entity_type="pipeline",
            entity_id=pipeline_name,
            details={"run_id": run_id},
        )
    
    def log_pipeline_complete(
        self,
        pipeline_name: str,
        run_id: str,
        duration_ms: int,
        success: bool = True,
        error: str = None,
    ) -> AuditEntry:
        entry = self.log(
            action=AuditAction.PIPELINE_COMPLETED if success else AuditAction.PIPELINE_FAILED,
            entity_type="pipeline",
            entity_id=pipeline_name,
            details={"run_id": run_id},
            success=success,
            error_message=error,
            duration_ms=duration_ms,
        )
        self.clear_context()
        return entry
    
    def log_tag_applied(self, dataset: str, tags: List[str]) -> AuditEntry:
        return self.log(
            action=AuditAction.TAG_APPLIED,
            entity_type="dataset",
            entity_id=dataset,
            details={"tags": tags},
        )
    
    def log_owner_assigned(
        self,
        dataset: str,
        owner_id: str,
        owner_type: str,
        ownership_type: str,
    ) -> AuditEntry:
        return self.log(
            action=AuditAction.OWNER_ASSIGNED,
            entity_type="dataset",
            entity_id=dataset,
            details={
                "owner_id": owner_id,
                "owner_type": owner_type,
                "ownership_type": ownership_type,
            },
        )
    
    def log_domain_assigned(self, dataset: str, domain: str) -> AuditEntry:
        return self.log(
            action=AuditAction.DOMAIN_ASSIGNED,
            entity_type="dataset",
            entity_id=dataset,
            details={"domain": domain},
        )
    
    def log_error(
        self,
        entity_type: str,
        entity_id: str,
        error: str,
        details: Dict = None,
    ) -> AuditEntry:
        return self.log(
            action=AuditAction.ERROR_OCCURRED,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details or {},
            success=False,
            error_message=error,
        )
    
    # Query methods
    def query(
        self,
        action: AuditAction = None,
        entity_type: str = None,
        entity_id: str = None,
        run_id: str = None,
        since: datetime = None,
        until: datetime = None,
        success: bool = None,
        limit: int = None,
    ) -> List[AuditEntry]:
        """
        Query audit entries with filters.
        
        Args:
            action: Filter by action type
            entity_type: Filter by entity type
            entity_id: Filter by entity ID (substring match)
            run_id: Filter by run ID
            since: Filter entries after this time
            until: Filter entries before this time
            success: Filter by success status
            limit: Maximum number of entries to return
        
        Returns:
            List of matching AuditEntry objects
        """
        results = self._entries.copy()
        
        if action:
            results = [e for e in results if e.action == action]
        if entity_type:
            results = [e for e in results if e.entity_type == entity_type]
        if entity_id:
            results = [e for e in results if entity_id in e.entity_id]
        if run_id:
            results = [e for e in results if e.run_id == run_id]
        if since:
            results = [e for e in results if e.timestamp >= since]
        if until:
            results = [e for e in results if e.timestamp <= until]
        if success is not None:
            results = [e for e in results if e.success == success]
        
        if limit:
            results = results[-limit:]
        
        return results
    
    def get_entity_history(self, entity_id: str) -> List[AuditEntry]:
        """Get complete history for an entity."""
        return self.query(entity_id=entity_id)
    
    def get_run_history(self, run_id: str) -> List[AuditEntry]:
        """Get all entries for a pipeline run."""
        return self.query(run_id=run_id)
    
    def get_recent_errors(self, hours: int = 24) -> List[AuditEntry]:
        """Get recent errors."""
        since = datetime.now() - timedelta(hours=hours)
        return self.query(since=since, success=False)
    
    def get_statistics(
        self,
        since: datetime = None,
        until: datetime = None,
    ) -> Dict[str, Any]:
        """Get audit statistics."""
        entries = self.query(since=since, until=until)
        
        action_counts = {}
        entity_counts = {}
        error_count = 0
        
        for entry in entries:
            action_counts[entry.action.value] = action_counts.get(entry.action.value, 0) + 1
            entity_counts[entry.entity_type] = entity_counts.get(entry.entity_type, 0) + 1
            if not entry.success:
                error_count += 1
        
        return {
            "total_entries": len(entries),
            "error_count": error_count,
            "success_rate": (len(entries) - error_count) / len(entries) * 100 if entries else 100,
            "by_action": action_counts,
            "by_entity_type": entity_counts,
        }
    
    # Persistence methods
    def flush(self) -> str:
        """Flush entries to disk."""
        if not self._entries:
            return None
        
        # Create daily log file
        date_str = datetime.now().strftime("%Y-%m-%d")
        log_file = self.log_dir / f"audit_{date_str}.csv"
        
        # Append to CSV
        file_exists = log_file.exists()
        with open(log_file, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                "timestamp", "action", "entity_type", "entity_id",
                "run_id", "user", "system", "details", "before_state",
                "after_state", "success", "error_message", "duration_ms"
            ])
            
            if not file_exists:
                writer.writeheader()
            
            for entry in self._entries:
                writer.writerow(entry.to_dict())
        
        return str(log_file)
    
    def load_history(
        self,
        days: int = 7,
    ) -> List[AuditEntry]:
        """Load entries from disk for the past N days."""
        entries = []
        
        for i in range(days):
            date = datetime.now() - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d")
            log_file = self.log_dir / f"audit_{date_str}.csv"
            
            if log_file.exists():
                with open(log_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        try:
                            entries.append(AuditEntry.from_dict(row))
                        except Exception:
                            pass  # Skip malformed entries
        
        return sorted(entries, key=lambda e: e.timestamp)
    
    def export_json(self, filepath: str) -> None:
        """Export current entries to JSON."""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump([e.to_dict() for e in self._entries], f, indent=2)
    
    def print_recent(self, n: int = 20) -> None:
        """Print recent audit entries."""
        for entry in self._entries[-n:]:
            print(entry)


# Global audit logger instance
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger(log_dir: str = "./audit_logs") -> AuditLogger:
    """Get the global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger(log_dir=log_dir)
    return _audit_logger


def audit_log(
    action: AuditAction,
    entity_type: str,
    entity_id: str,
    **kwargs,
) -> AuditEntry:
    """Log an audit entry using the global logger."""
    return get_audit_logger().log(action, entity_type, entity_id, **kwargs)
