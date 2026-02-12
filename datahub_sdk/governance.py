"""
Governance utilities for DataHub SDK.

Provides high-level functions for managing:
- Domains
- Glossary terms
- Tags
- Ownership

These can be used to set up governance once, then applied
automatically by the ETL pipelines.
"""
from typing import List, Dict, Optional, Union
from dataclasses import dataclass

from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.metadata.schema_classes import (
    GlossaryTermInfoClass,
    GlossaryNodeInfoClass,
    EditableDatasetPropertiesClass,
)
from datahub.metadata.urns import GlossaryTermUrn

from datahub_sdk.client import DataHubClient
from datahub_sdk.models import DomainInfo, GlossaryTermInfo, OwnerInfo


class GovernanceManager:
    """
    Manager for setting up and maintaining data governance.
    
    Use this class to configure domains, glossary terms, and
    standard tags/ownership that will be applied to datasets.
    
    Example:
        >>> from datahub_sdk import GovernanceManager
        >>> 
        >>> gov = GovernanceManager()
        >>> 
        >>> # Create domains
        >>> gov.create_domains([
        ...     DomainInfo("investment", "Investment", "Portfolio and P&L data"),
        ...     DomainInfo("risk", "Risk", "Risk analytics and exposure data"),
        ... ])
        >>> 
        >>> # Create glossary terms
        >>> gov.create_glossary_terms([
        ...     GlossaryTermInfo("nav", "NAV", "Net Asset Value", "portfolio_terms"),
        ...     GlossaryTermInfo("var", "VaR", "Value at Risk", "risk_terms"),
        ... ])
        >>> 
        >>> # Apply governance to a dataset
        >>> gov.apply_governance(
        ...     dataset="positions.csv",
        ...     domain="investment",
        ...     tags=["book-of-record", "eod"],
        ...     owners=[OwnerInfo("portfolio-management", "GROUP")],
        ... )
    """
    
    def __init__(self, client: DataHubClient = None):
        self._client = client or DataHubClient()
    
    @property
    def client(self) -> DataHubClient:
        return self._client
    
    # =========================================================================
    # DOMAINS
    # =========================================================================
    
    def create_domains(
        self,
        domains: List[Union[DomainInfo, Dict[str, str]]],
    ) -> List[str]:
        """
        Create multiple domains.
        
        Args:
            domains: List of DomainInfo objects or dicts with id, name, description
        
        Returns:
            List of domain URNs
        
        Example:
            >>> gov.create_domains([
            ...     {"id": "investment", "name": "Investment", "description": "..."},
            ...     DomainInfo("risk", "Risk Management", "Risk data"),
            ... ])
        """
        urns = []
        for domain in domains:
            if isinstance(domain, DomainInfo):
                urn = self._client.create_domain(
                    domain.id, domain.name, domain.description
                )
            else:
                urn = self._client.create_domain(
                    domain["id"], domain["name"], domain.get("description")
                )
            urns.append(urn)
        return urns
    
    # =========================================================================
    # GLOSSARY
    # =========================================================================
    
    def create_glossary_group(
        self,
        group_id: str,
        name: str,
        description: str = None,
    ) -> str:
        """
        Create a glossary term group/category.
        
        Args:
            group_id: Unique group identifier
            name: Display name
            description: Group description
        
        Returns:
            Group URN
        """
        group_urn = f"urn:li:glossaryNode:{group_id}"
        
        self._client._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=group_urn,
            aspect=GlossaryNodeInfoClass(
                definition=description or f"Glossary group: {name}",
                name=name,
            ),
        ))
        
        print(f"[DataHub SDK] Created glossary group: {name}")
        return group_urn
    
    def create_glossary_term(
        self,
        term_id: str,
        name: str,
        definition: str,
        group: str = None,
    ) -> str:
        """
        Create a glossary term.
        
        Args:
            term_id: Unique term identifier
            name: Display name
            definition: Term definition
            group: Parent group ID (optional)
        
        Returns:
            Term URN
        """
        term_urn = str(GlossaryTermUrn(term_id))
        
        term_info = GlossaryTermInfoClass(
            definition=definition,
            termSource="INTERNAL",
            name=name,
            parentNode=f"urn:li:glossaryNode:{group}" if group else None,
        )
        
        self._client._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=term_urn,
            aspect=term_info,
        ))
        
        print(f"[DataHub SDK] Created glossary term: {name}")
        return term_urn
    
    def create_glossary_terms(
        self,
        terms: List[Union[GlossaryTermInfo, Dict[str, str]]],
    ) -> List[str]:
        """
        Create multiple glossary terms.
        
        Args:
            terms: List of GlossaryTermInfo objects or dicts
        
        Returns:
            List of term URNs
        """
        urns = []
        for term in terms:
            if isinstance(term, GlossaryTermInfo):
                urn = self.create_glossary_term(
                    term.id, term.name, term.definition, term.group
                )
            else:
                urn = self.create_glossary_term(
                    term["id"], term["name"], term["definition"], term.get("group")
                )
            urns.append(urn)
        return urns
    
    # =========================================================================
    # APPLY GOVERNANCE
    # =========================================================================
    
    def apply_governance(
        self,
        dataset: str,
        domain: str = None,
        tags: List[str] = None,
        owners: List[Union[OwnerInfo, Dict]] = None,
        documentation: str = None,
    ) -> None:
        """
        Apply governance settings to a dataset.
        
        This is a convenience method that applies domain, tags,
        ownership, and documentation in one call.
        
        Args:
            dataset: Dataset name
            domain: Domain to assign
            tags: Tags to apply
            owners: Owners to assign
            documentation: Rich markdown documentation
        
        Example:
            >>> gov.apply_governance(
            ...     dataset="data/processed/daily_pnl.csv",
            ...     domain="investment",
            ...     tags=["derived", "performance", "management-reporting"],
            ...     owners=[
            ...         OwnerInfo("data-engineering", "GROUP", OwnershipType.TECHNICAL_OWNER),
            ...         OwnerInfo("cfo-office", "GROUP", OwnershipType.BUSINESS_OWNER),
            ...     ],
            ...     documentation="# Daily P&L\\nP&L aggregated by fund and strategy...",
            ... )
        """
        if domain:
            self._client.assign_domain(dataset, domain)
        
        if tags:
            self._client.apply_tags(dataset, tags)
        
        if owners:
            self._client.apply_ownership(dataset, owners)
        
        if documentation:
            self.add_documentation(dataset, documentation)
    
    def add_documentation(self, dataset: str, documentation: str) -> None:
        """
        Add rich markdown documentation to a dataset.
        
        Args:
            dataset: Dataset name
            documentation: Markdown documentation
        
        Example:
            >>> gov.add_documentation(
            ...     "positions.csv",
            ...     '''# Positions
            ...     Current holdings by fund and strategy.
            ...     
            ...     ## Columns
            ...     - `security_id`: Unique security identifier
            ...     - `quantity`: Number of shares/units
            ...     ''',
            ... )
        """
        dataset_urn = self._client._make_dataset_urn(dataset)
        
        self._client._emitter.emit(MetadataChangeProposalWrapper(
            entityUrn=dataset_urn,
            aspect=EditableDatasetPropertiesClass(description=documentation),
        ))
        
        print(f"[DataHub SDK] Added documentation to {dataset}")
    
    # =========================================================================
    # BULK GOVERNANCE
    # =========================================================================
    
    def setup_hedge_fund_governance(self) -> None:
        """
        Pre-configured governance setup for hedge fund use case.
        
        Creates standard domains, glossary terms, and tags
        commonly used in hedge fund data platforms.
        
        Example:
            >>> gov = GovernanceManager()
            >>> gov.setup_hedge_fund_governance()
        """
        print("\n[DataHub SDK] Setting up hedge fund governance...")
        
        # Domains
        domains = [
            DomainInfo("investment", "Investment", "Portfolio management and performance data"),
            DomainInfo("trading", "Trading", "Trade execution and order management"),
            DomainInfo("risk", "Risk", "Risk analytics and exposure monitoring"),
            DomainInfo("operations", "Operations", "Middle and back office data"),
            DomainInfo("market_data", "Market Data", "External market data feeds"),
            DomainInfo("compliance", "Compliance", "Regulatory and compliance data"),
        ]
        self.create_domains(domains)
        
        # Glossary groups
        groups = [
            ("portfolio_terms", "Portfolio Management", "Terms related to portfolio positions"),
            ("risk_terms", "Risk Management", "Terms related to risk measurement"),
            ("trading_terms", "Trading & Execution", "Terms related to trade execution"),
            ("reference_data", "Reference Data", "Master data and identifiers"),
        ]
        for group_id, name, desc in groups:
            self.create_glossary_group(group_id, name, desc)
        
        # Core glossary terms
        terms = [
            GlossaryTermInfo("nav", "Net Asset Value (NAV)", 
                           "Total value of fund assets minus liabilities", "portfolio_terms"),
            GlossaryTermInfo("aum", "Assets Under Management (AUM)",
                           "Total market value of assets managed by the fund", "portfolio_terms"),
            GlossaryTermInfo("unrealized_pnl", "Unrealized P&L",
                           "Paper profit/loss on open positions", "portfolio_terms"),
            GlossaryTermInfo("var", "Value at Risk (VaR)",
                           "Maximum expected loss at a confidence level", "risk_terms"),
            GlossaryTermInfo("exposure", "Exposure",
                           "Total market value in a dimension", "risk_terms"),
            GlossaryTermInfo("notional", "Notional Value",
                           "Total face value of a trade", "trading_terms"),
            GlossaryTermInfo("isin", "ISIN",
                           "International Securities Identification Number", "reference_data"),
        ]
        self.create_glossary_terms(terms)
        
        print("[DataHub SDK] Hedge fund governance setup complete!")
