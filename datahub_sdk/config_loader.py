"""
Configuration Loader for DataHub SDK.

Loads static configuration from CSV files:
- domains.csv
- glossary_terms.csv
- tags.csv
- ownership_mapping.csv
- datasets.csv
- data_quality_rules.csv
"""
import pandas as pd
import fnmatch
from typing import Dict, List, Optional, Any, Union
from pathlib import Path
from dataclasses import dataclass

from datahub_sdk.models import (
    DomainInfo,
    GlossaryTermInfo,
    OwnerInfo,
    OwnershipType,
)


@dataclass
class DatasetConfig:
    """Configuration for a dataset from CSV."""
    name: str
    description: str
    domain: str
    tags: List[str]
    sla_time: str
    criticality: str
    source_system: str
    refresh_frequency: str


class ConfigLoader:
    """
    Loads and manages static configuration from CSV files.
    
    Example:
        >>> config = ConfigLoader("./config")
        >>> 
        >>> # Load all configuration
        >>> config.load_all()
        >>> 
        >>> # Get domains
        >>> domains = config.get_domains()
        >>> 
        >>> # Get owners for a dataset
        >>> owners = config.get_owners_for_dataset("positions.csv")
        >>> 
        >>> # Get DQ rules for a dataset
        >>> rules = config.get_rules_for_dataset("positions.csv")
    """
    
    def __init__(self, config_dir: str = "./config"):
        self.config_dir = Path(config_dir)
        
        # Loaded data
        self._domains: pd.DataFrame = None
        self._glossary_terms: pd.DataFrame = None
        self._tags: pd.DataFrame = None
        self._ownership_mapping: pd.DataFrame = None
        self._datasets: pd.DataFrame = None
        self._dq_rules: pd.DataFrame = None
    
    def load_all(self) -> None:
        """Load all configuration files."""
        self.load_domains()
        self.load_glossary_terms()
        self.load_tags()
        self.load_ownership_mapping()
        self.load_datasets()
        self.load_dq_rules()
    
    def load_domains(self) -> pd.DataFrame:
        """Load domains configuration."""
        path = self.config_dir / "domains.csv"
        if path.exists():
            self._domains = pd.read_csv(path)
        else:
            self._domains = pd.DataFrame(columns=["domain_id", "name", "description"])
        return self._domains
    
    def load_glossary_terms(self) -> pd.DataFrame:
        """Load glossary terms configuration."""
        path = self.config_dir / "glossary_terms.csv"
        if path.exists():
            self._glossary_terms = pd.read_csv(path)
        else:
            self._glossary_terms = pd.DataFrame(columns=["term_id", "name", "definition", "group"])
        return self._glossary_terms
    
    def load_tags(self) -> pd.DataFrame:
        """Load tags configuration."""
        path = self.config_dir / "tags.csv"
        if path.exists():
            self._tags = pd.read_csv(path)
        else:
            self._tags = pd.DataFrame(columns=["tag_name", "description", "category"])
        return self._tags
    
    def load_ownership_mapping(self) -> pd.DataFrame:
        """Load ownership mapping configuration."""
        path = self.config_dir / "ownership_mapping.csv"
        if path.exists():
            self._ownership_mapping = pd.read_csv(path)
        else:
            self._ownership_mapping = pd.DataFrame(columns=[
                "dataset_pattern", "owner_id", "owner_type", "ownership_type", "description"
            ])
        return self._ownership_mapping
    
    def load_datasets(self) -> pd.DataFrame:
        """Load datasets configuration."""
        path = self.config_dir / "datasets.csv"
        if path.exists():
            self._datasets = pd.read_csv(path)
        else:
            self._datasets = pd.DataFrame(columns=[
                "dataset_name", "description", "domain", "tags", 
                "sla_time", "criticality", "source_system", "refresh_frequency"
            ])
        return self._datasets
    
    def load_dq_rules(self) -> pd.DataFrame:
        """Load data quality rules configuration."""
        path = self.config_dir / "data_quality_rules.csv"
        if path.exists():
            self._dq_rules = pd.read_csv(path)
        else:
            self._dq_rules = pd.DataFrame(columns=[
                "rule_id", "dataset_pattern", "column", "dimension",
                "rule_type", "rule_expression", "threshold", "severity", "description"
            ])
        return self._dq_rules
    
    # =========================================================================
    # DOMAIN METHODS
    # =========================================================================
    
    def get_domains(self) -> List[DomainInfo]:
        """Get all domains as DomainInfo objects."""
        if self._domains is None:
            self.load_domains()
        
        return [
            DomainInfo(
                id=row["domain_id"],
                name=row["name"],
                description=row.get("description"),
            )
            for _, row in self._domains.iterrows()
        ]
    
    def get_domain(self, domain_id: str) -> Optional[DomainInfo]:
        """Get a specific domain."""
        domains = self.get_domains()
        return next((d for d in domains if d.id == domain_id), None)
    
    # =========================================================================
    # GLOSSARY METHODS
    # =========================================================================
    
    def get_glossary_terms(self, group: str = None) -> List[GlossaryTermInfo]:
        """Get glossary terms, optionally filtered by group."""
        if self._glossary_terms is None:
            self.load_glossary_terms()
        
        df = self._glossary_terms
        if group:
            df = df[df["group"] == group]
        
        return [
            GlossaryTermInfo(
                id=row["term_id"],
                name=row["name"],
                definition=row["definition"],
                group=row.get("group"),
            )
            for _, row in df.iterrows()
        ]
    
    def get_glossary_groups(self) -> List[str]:
        """Get unique glossary groups."""
        if self._glossary_terms is None:
            self.load_glossary_terms()
        return self._glossary_terms["group"].unique().tolist()
    
    # =========================================================================
    # TAG METHODS
    # =========================================================================
    
    def get_tags(self, category: str = None) -> List[Dict[str, str]]:
        """Get tags, optionally filtered by category."""
        if self._tags is None:
            self.load_tags()
        
        df = self._tags
        if category:
            df = df[df["category"] == category]
        
        return df.to_dict("records")
    
    def get_tag_names(self, category: str = None) -> List[str]:
        """Get just the tag names."""
        tags = self.get_tags(category)
        return [t["tag_name"] for t in tags]
    
    def get_tag_categories(self) -> List[str]:
        """Get unique tag categories."""
        if self._tags is None:
            self.load_tags()
        return self._tags["category"].unique().tolist()
    
    # =========================================================================
    # OWNERSHIP METHODS
    # =========================================================================
    
    def get_owners_for_dataset(self, dataset_name: str) -> List[OwnerInfo]:
        """Get owners that match a dataset by pattern."""
        if self._ownership_mapping is None:
            self.load_ownership_mapping()
        
        owners = []
        for _, row in self._ownership_mapping.iterrows():
            pattern = row["dataset_pattern"]
            if fnmatch.fnmatch(dataset_name, pattern):
                try:
                    ownership_type = OwnershipType(row["ownership_type"])
                except ValueError:
                    ownership_type = OwnershipType.TECHNICAL_OWNER
                
                owners.append(OwnerInfo(
                    id=row["owner_id"],
                    type=row["owner_type"],
                    ownership_type=ownership_type,
                ))
        
        return owners
    
    # =========================================================================
    # DATASET CONFIG METHODS
    # =========================================================================
    
    def get_dataset_config(self, dataset_name: str) -> Optional[DatasetConfig]:
        """Get configuration for a specific dataset."""
        if self._datasets is None:
            self.load_datasets()
        
        # Try exact match first
        match = self._datasets[self._datasets["dataset_name"] == dataset_name]
        
        # Try pattern match if no exact match
        if match.empty:
            for _, row in self._datasets.iterrows():
                if fnmatch.fnmatch(dataset_name, row["dataset_name"]):
                    match = pd.DataFrame([row])
                    break
        
        if match.empty:
            return None
        
        row = match.iloc[0]
        tags = row.get("tags", "").split(",") if pd.notna(row.get("tags")) else []
        
        return DatasetConfig(
            name=dataset_name,
            description=row.get("description", ""),
            domain=row.get("domain", ""),
            tags=[t.strip() for t in tags],
            sla_time=row.get("sla_time", ""),
            criticality=row.get("criticality", ""),
            source_system=row.get("source_system", ""),
            refresh_frequency=row.get("refresh_frequency", ""),
        )
    
    def get_all_dataset_configs(self) -> List[DatasetConfig]:
        """Get all dataset configurations."""
        if self._datasets is None:
            self.load_datasets()
        
        configs = []
        for _, row in self._datasets.iterrows():
            tags = row.get("tags", "").split(",") if pd.notna(row.get("tags")) else []
            configs.append(DatasetConfig(
                name=row["dataset_name"],
                description=row.get("description", ""),
                domain=row.get("domain", ""),
                tags=[t.strip() for t in tags],
                sla_time=row.get("sla_time", ""),
                criticality=row.get("criticality", ""),
                source_system=row.get("source_system", ""),
                refresh_frequency=row.get("refresh_frequency", ""),
            ))
        return configs
    
    # =========================================================================
    # DQ RULES METHODS
    # =========================================================================
    
    def get_rules_for_dataset(self, dataset_name: str) -> pd.DataFrame:
        """Get DQ rules that apply to a dataset."""
        if self._dq_rules is None:
            self.load_dq_rules()
        
        matching = self._dq_rules[
            self._dq_rules["dataset_pattern"].apply(
                lambda p: fnmatch.fnmatch(dataset_name, p)
            )
        ]
        return matching
    
    def get_rules_by_dimension(self, dimension: str) -> pd.DataFrame:
        """Get DQ rules filtered by dimension."""
        if self._dq_rules is None:
            self.load_dq_rules()
        return self._dq_rules[self._dq_rules["dimension"] == dimension]
    
    def get_all_rules(self) -> pd.DataFrame:
        """Get all DQ rules."""
        if self._dq_rules is None:
            self.load_dq_rules()
        return self._dq_rules
    
    # =========================================================================
    # UTILITY METHODS
    # =========================================================================
    
    def validate(self) -> Dict[str, List[str]]:
        """Validate configuration files and return any issues."""
        issues = {
            "errors": [],
            "warnings": [],
        }
        
        # Check files exist
        expected_files = [
            "domains.csv", "glossary_terms.csv", "tags.csv",
            "ownership_mapping.csv", "datasets.csv", "data_quality_rules.csv"
        ]
        
        for filename in expected_files:
            path = self.config_dir / filename
            if not path.exists():
                issues["warnings"].append(f"Missing config file: {filename}")
        
        # Validate domains referenced in datasets exist
        if self._domains is not None and self._datasets is not None:
            domain_ids = set(self._domains["domain_id"])
            for _, row in self._datasets.iterrows():
                domain = row.get("domain")
                if domain and domain not in domain_ids:
                    issues["errors"].append(
                        f"Dataset '{row['dataset_name']}' references unknown domain '{domain}'"
                    )
        
        return issues
    
    def summary(self) -> str:
        """Get configuration summary."""
        self.load_all()
        
        lines = [
            "Configuration Summary",
            "=" * 40,
            f"Domains: {len(self._domains)}",
            f"Glossary Terms: {len(self._glossary_terms)}",
            f"Tags: {len(self._tags)}",
            f"Ownership Mappings: {len(self._ownership_mapping)}",
            f"Dataset Configs: {len(self._datasets)}",
            f"DQ Rules: {len(self._dq_rules)}",
        ]
        return "\n".join(lines)


# Global config instance
_config: Optional[ConfigLoader] = None


def get_config(config_dir: str = "./config") -> ConfigLoader:
    """Get the global config loader instance."""
    global _config
    if _config is None:
        _config = ConfigLoader(config_dir)
        _config.load_all()
    return _config


def load_config(config_dir: str = "./config") -> ConfigLoader:
    """Load configuration from directory."""
    config = ConfigLoader(config_dir)
    config.load_all()
    return config
