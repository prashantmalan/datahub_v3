"""
Governance Setup for Multi-Asset Hedge Fund.

Configures:
- Domains: Investment, Operations, Risk, Compliance
- Glossary: Financial terms (NAV, P&L, VaR, Greeks, etc.)
- Tags: PII, Market Data, Reference Data, Derived
- Ownership: Front Office, Middle Office, Operations

Usage:
    python pipelines/setup_governance.py
"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from config.settings import RAW_DATA_DIR, PROCESSED_DATA_DIR, DATAHUB_GMS_URL
from pipelines.datahub_utils import DataHubEmitter

from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.metadata.schema_classes import (
    GlossaryTermInfoClass,
    GlossaryNodeInfoClass,
    EditableDatasetPropertiesClass,
)
from datahub.metadata.urns import GlossaryTermUrn, GlossaryNodeUrn

console = Console()


class HedgeFundGovernanceSetup:
    """Configure governance for hedge fund data platform."""
    
    def __init__(self):
        self.emitter = DataHubEmitter()
        
        if not self.emitter.test_connection():
            raise ConnectionError("Cannot connect to DataHub")
        
        self.datasets = {
            "securities": "data/raw/securities.csv",
            "market_data": "data/raw/market_data.csv",
            "positions": "data/raw/positions.csv",
            "trades": "data/raw/trades.csv",
            "counterparties": "data/raw/counterparties.csv",
            "enriched_positions": "data/processed/enriched_positions.csv",
            "daily_pnl": "data/processed/daily_pnl.csv",
            "risk_exposure": "data/processed/risk_exposure.csv",
            "trade_analytics": "data/processed/trade_analytics.csv",
        }
    
    def step_1_create_domains(self):
        """Create organizational domains for hedge fund."""
        console.print(Panel("[bold]Step 1: Create Domains[/bold]", style="blue"))
        
        domains = [
            {
                "id": "investment",
                "name": "Investment",
                "description": "Investment and portfolio management data. Includes positions, "
                              "P&L, performance attribution, and alpha generation analytics.",
            },
            {
                "id": "trading",
                "name": "Trading",
                "description": "Trade execution and transaction data. Includes order management, "
                              "execution analytics, and counterparty activity.",
            },
            {
                "id": "risk",
                "name": "Risk",
                "description": "Risk management and monitoring data. Includes exposure reports, "
                              "VaR calculations, stress tests, and limit monitoring.",
            },
            {
                "id": "operations",
                "name": "Operations",
                "description": "Middle and back office operations data. Includes settlement, "
                              "reconciliation, and corporate actions.",
            },
            {
                "id": "market_data",
                "name": "Market Data",
                "description": "External market data feeds. Includes prices, rates, indices, "
                              "and reference data from vendors like Bloomberg and Refinitiv.",
            },
            {
                "id": "compliance",
                "name": "Compliance",
                "description": "Regulatory and compliance data. Includes counterparty due diligence, "
                              "trade surveillance, and regulatory reporting.",
            },
        ]
        
        for domain in domains:
            self.emitter.create_domain(
                domain_id=domain["id"],
                name=domain["name"],
                description=domain["description"],
            )
        
        # Assign datasets to domains
        domain_assignments = {
            "securities": "market_data",
            "market_data": "market_data",
            "positions": "investment",
            "trades": "trading",
            "counterparties": "compliance",
            "enriched_positions": "investment",
            "daily_pnl": "investment",
            "risk_exposure": "risk",
            "trade_analytics": "trading",
        }
        
        console.print("  Assigning datasets to domains...")
        for dataset_key, domain_id in domain_assignments.items():
            if dataset_key in self.datasets:
                self.emitter.assign_domain(self.datasets[dataset_key], domain_id)
        
        console.print("[green]  ✓ Domains created and assigned[/green]\n")
    
    def step_2_create_glossary_terms(self):
        """Create financial glossary terms."""
        console.print(Panel("[bold]Step 2: Create Financial Glossary[/bold]", style="blue"))
        
        # Create term groups
        term_groups = [
            ("portfolio_terms", "Portfolio Management", "Terms related to portfolio positions and performance"),
            ("risk_terms", "Risk Management", "Terms related to risk measurement and monitoring"),
            ("trading_terms", "Trading & Execution", "Terms related to trade execution and operations"),
            ("reference_data", "Reference Data", "Master data and identifiers"),
        ]
        
        for group_id, name, desc in term_groups:
            group_urn = f"urn:li:glossaryNode:{group_id}"
            group_info = GlossaryNodeInfoClass(definition=desc, name=name)
            self.emitter.emitter.emit(MetadataChangeProposalWrapper(
                entityUrn=group_urn, aspect=group_info
            ))
            console.print(f"  Created group: {name}")
        
        # Financial terms
        terms = [
            # Portfolio terms
            ("nav", "Net Asset Value (NAV)", "portfolio_terms",
             "Total value of a fund's assets minus liabilities. Calculated daily for most hedge funds."),
            ("aum", "Assets Under Management (AUM)", "portfolio_terms",
             "Total market value of assets managed by the fund across all strategies."),
            ("unrealized_pnl", "Unrealized P&L", "portfolio_terms",
             "Paper profit or loss on open positions. Calculated as (Current Price - Avg Cost) × Quantity."),
            ("realized_pnl", "Realized P&L", "portfolio_terms",
             "Actual profit or loss from closed positions after trade settlement."),
            ("cost_basis", "Cost Basis", "portfolio_terms",
             "Original purchase price of a position including transaction costs."),
            ("market_value", "Market Value", "portfolio_terms",
             "Current value of a position. Calculated as Quantity × Current Price."),
            
            # Risk terms
            ("var", "Value at Risk (VaR)", "risk_terms",
             "Maximum expected loss over a time period at a given confidence level. "
             "Common parameters: 1-day 95% or 10-day 99%."),
            ("exposure", "Exposure", "risk_terms",
             "Total market value of positions in a particular dimension (asset class, region, sector)."),
            ("beta", "Beta", "risk_terms",
             "Measure of systematic risk. Indicates sensitivity of returns to market movements."),
            ("delta", "Delta", "risk_terms",
             "Rate of change of option price with respect to underlying asset price."),
            ("gross_exposure", "Gross Exposure", "risk_terms",
             "Sum of absolute values of long and short positions. Indicates leverage."),
            ("net_exposure", "Net Exposure", "risk_terms",
             "Long exposure minus short exposure. Indicates directional bias."),
            
            # Trading terms
            ("notional", "Notional Value", "trading_terms",
             "Total face value of a trade. For derivatives, the underlying value rather than premium paid."),
            ("commission", "Commission", "trading_terms",
             "Fees paid to brokers for trade execution. Usually expressed in bps of notional."),
            ("execution_venue", "Execution Venue", "trading_terms",
             "Exchange or platform where trade was executed (NYSE, BATS, Dark Pool, OTC)."),
            ("settlement_date", "Settlement Date", "trading_terms",
             "Date when securities and cash are exchanged. Typically T+2 for equities."),
            ("counterparty", "Counterparty", "trading_terms",
             "Entity on the other side of a trade (prime broker, dealer, exchange)."),
            
            # Reference data
            ("isin", "ISIN", "reference_data",
             "International Securities Identification Number. 12-character alphanumeric code."),
            ("sedol", "SEDOL", "reference_data",
             "Stock Exchange Daily Official List. 7-character UK security identifier."),
            ("lei", "LEI", "reference_data",
             "Legal Entity Identifier. 20-character code for counterparty identification."),
            ("ticker", "Ticker Symbol", "reference_data",
             "Short code used to identify a security on an exchange."),
        ]
        
        for term_id, name, group_id, definition in terms:
            term_urn = str(GlossaryTermUrn(term_id))
            group_urn = f"urn:li:glossaryNode:{group_id}"
            
            term_info = GlossaryTermInfoClass(
                definition=definition,
                termSource="INTERNAL",
                name=name,
                parentNode=group_urn,
            )
            
            self.emitter.emitter.emit(MetadataChangeProposalWrapper(
                entityUrn=term_urn, aspect=term_info
            ))
            console.print(f"  Created term: {name}")
        
        console.print("[green]  ✓ Glossary terms created[/green]\n")
    
    def step_3_apply_tags(self):
        """Apply classification tags to datasets."""
        console.print(Panel("[bold]Step 3: Apply Tags[/bold]", style="blue"))
        
        tag_assignments = {
            "securities": ["reference-data", "master-data", "sod"],
            "market_data": ["market-data", "vendor-feed", "intraday"],
            "positions": ["position-data", "book-of-record", "eod"],
            "trades": ["transaction-data", "audit-trail", "real-time"],
            "counterparties": ["reference-data", "pii", "kyc-aml"],
            "enriched_positions": ["derived", "portfolio-analytics", "eod"],
            "daily_pnl": ["derived", "performance", "management-reporting"],
            "risk_exposure": ["derived", "risk-analytics", "regulatory"],
            "trade_analytics": ["derived", "tca", "best-execution"],
        }
        
        for dataset_key, tags in tag_assignments.items():
            if dataset_key in self.datasets:
                self.emitter.emit_tags(self.datasets[dataset_key], tags)
        
        console.print("[green]  ✓ Tags applied[/green]\n")
    
    def step_4_assign_ownership(self):
        """Assign owners to datasets."""
        console.print(Panel("[bold]Step 4: Assign Ownership[/bold]", style="blue"))
        
        ownership_config = {
            "securities": [
                {"id": "data-engineering", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
                {"id": "reference-data-team", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
            ],
            "market_data": [
                {"id": "data-engineering", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
                {"id": "quant-research", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
            ],
            "positions": [
                {"id": "portfolio-systems", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
                {"id": "portfolio-management", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
            ],
            "trades": [
                {"id": "trading-systems", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
                {"id": "trading-desk", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
            ],
            "counterparties": [
                {"id": "operations", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
                {"id": "compliance", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
            ],
            "enriched_positions": [
                {"id": "data-engineering", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
                {"id": "portfolio-management", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
                {"id": "risk-management", "type": "GROUP", "ownership_type": "DATA_STEWARD"},
            ],
            "daily_pnl": [
                {"id": "data-engineering", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
                {"id": "cfo-office", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
            ],
            "risk_exposure": [
                {"id": "data-engineering", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
                {"id": "risk-management", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
            ],
            "trade_analytics": [
                {"id": "data-engineering", "type": "GROUP", "ownership_type": "TECHNICAL_OWNER"},
                {"id": "trading-desk", "type": "GROUP", "ownership_type": "BUSINESS_OWNER"},
                {"id": "compliance", "type": "GROUP", "ownership_type": "DATA_STEWARD"},
            ],
        }
        
        for dataset_key, owners in ownership_config.items():
            if dataset_key in self.datasets:
                self.emitter.emit_ownership(self.datasets[dataset_key], owners)
        
        console.print("[green]  ✓ Ownership assigned[/green]\n")
    
    def step_5_add_documentation(self):
        """Add rich documentation to key datasets."""
        console.print(Panel("[bold]Step 5: Add Documentation[/bold]", style="blue"))
        
        docs = {
            "enriched_positions": """# Enriched Positions

Positions enriched with current market values and unrealized P&L.

## Data Sources
- **positions.csv**: Current holdings from portfolio management system
- **securities.csv**: Instrument reference data
- **market_data.csv**: Latest prices from Bloomberg/Refinitiv

## Key Metrics
| Field | Description | Formula |
|-------|-------------|---------|
| `market_value` | Current position value | Quantity × Current Price |
| `cost_basis` | Original investment | Quantity × Avg Cost |
| `unrealized_pnl` | Paper P&L | Market Value - Cost Basis |
| `pnl_percent` | Return % | (Unrealized P&L / Cost Basis) × 100 |

## Refresh Schedule
- **Frequency**: End of Day (EOD)
- **Time**: 6:00 PM EST
- **Dependency**: Market data must be loaded first

## Data Quality
- All positions must have valid security references
- Market values must be non-null and finite
- Currency conversion applied for non-USD positions

## Access Control
- **Read**: Portfolio Managers, Risk, Compliance
- **Write**: Data Engineering only
""",
            "daily_pnl": """# Daily P&L Summary

P&L aggregated by fund, strategy, and asset class.

## Dimensions
- **Fund**: Legal entity (Alpha Equity, Global Macro, etc.)
- **Strategy**: Trading strategy (Long, Short, Carry, etc.)
- **Asset Class**: Equity, Fixed Income, FX, Derivatives, Commodities

## Metrics
| Metric | Description |
|--------|-------------|
| `market_value` | Total market value by dimension |
| `unrealized_pnl` | Total unrealized P&L |
| `pnl_percent` | Weighted return percentage |
| `position_count` | Number of positions |
| `long_positions` | Count of long positions |
| `short_positions` | Count of short positions |

## Reconciliation
This dataset reconciles to enriched_positions.csv at position level.

## Usage
- Executive dashboards
- Performance attribution
- Investor reporting (monthly letters)
""",
            "risk_exposure": """# Risk Exposure Report

Exposure breakdown by asset class, country, and fund.

## Dimensions Tracked
1. **Asset Class**: Equity, Fixed Income, FX, Derivatives, Commodities
2. **Country**: Geographic exposure (US, GB, JP, etc.)
3. **Fund**: Exposure by legal fund entity

## Metrics
- `exposure`: Absolute market value
- `exposure_pct`: Percentage of total
- `position_count`: Number of contributing positions

## Regulatory Requirements
This data supports:
- Form PF reporting (SEC)
- AIFMD Annex IV (EU)
- MiFID II RTS 28 (UK/EU)

## Limits
Risk Management sets limits on:
- Single country exposure: Max 40%
- Single asset class: Max 60%
- Gross exposure: Max 200% of NAV
""",
        }
        
        for dataset_key, description in docs.items():
            if dataset_key in self.datasets:
                dataset_urn = self.emitter._make_dataset_urn(self.datasets[dataset_key])
                
                editable_props = EditableDatasetPropertiesClass(description=description)
                
                self.emitter.emitter.emit(MetadataChangeProposalWrapper(
                    entityUrn=dataset_urn, aspect=editable_props
                ))
                
                console.print(f"  Added documentation for {dataset_key}")
        
        console.print("[green]  ✓ Documentation added[/green]\n")
    
    def run(self):
        """Run all governance setup steps."""
        console.print("\n")
        console.print(Panel.fit(
            "[bold blue]🏦 Hedge Fund Governance Setup[/bold blue]\n"
            "Configuring domains, glossary, tags, and ownership",
            border_style="blue",
        ))
        console.print()
        
        start_time = datetime.now()
        
        try:
            self.step_1_create_domains()
            self.step_2_create_glossary_terms()
            self.step_3_apply_tags()
            self.step_4_assign_ownership()
            self.step_5_add_documentation()
            
            elapsed = (datetime.now() - start_time).total_seconds()
            
            console.print(Panel("[bold]Governance Summary[/bold]", style="green"))
            
            table = Table()
            table.add_column("Feature", style="cyan")
            table.add_column("Items Created", justify="right", style="green")
            
            table.add_row("Domains", "6")
            table.add_row("Glossary Term Groups", "4")
            table.add_row("Glossary Terms", "20")
            table.add_row("Tags Applied", "9 datasets")
            table.add_row("Ownership Assigned", "9 datasets")
            table.add_row("Documentation", "3 datasets")
            
            console.print(table)
            
            console.print(f"\n[bold green]✅ Governance setup complete![/bold green]")
            console.print(f"Duration: {elapsed:.2f}s")
            console.print(f"\n[dim]View results at: http://localhost:9002[/dim]\n")
            
        except Exception as e:
            console.print(f"\n[red]Governance setup failed: {e}[/red]")
            raise


def main():
    setup = HedgeFundGovernanceSetup()
    setup.run()


if __name__ == "__main__":
    main()
