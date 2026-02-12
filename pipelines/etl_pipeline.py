"""
ETL Pipeline with Full Metadata Emission

This pipeline demonstrates:
1. Static configuration from CSV files
2. Dynamic metadata from pipeline execution
3. BCBS 239 data quality checks
4. Dataset profiling for Stats tab
5. Audit logging with history
6. Comprehensive lineage tracking

Run: python pipelines/etl_pipeline.py
"""
import sys
sys.path.insert(0, "c:/datahub_v3")

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

# Import SDK components
from datahub_sdk import (
    DataHubClient,
    PipelineContext,
    GovernanceManager,
    # Config
    ConfigLoader,
    get_config,
    # Data Quality
    DataQualityChecker,
    DQDimension,
    run_dq_checks,
    # Profiling
    DatasetProfiler,
    profile_dataset,
    # Audit
    AuditLogger,
    AuditAction,
    get_audit_logger,
)

console = Console()
fake = Faker()
Faker.seed(42)
np.random.seed(42)

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


# =============================================================================
# DATA GENERATION
# =============================================================================

def generate_securities(n: int = 50) -> pd.DataFrame:
    """Generate security master data."""
    securities = []
    for i in range(n):
        sec_type = np.random.choice(["EQUITY", "BOND", "OPTION", "FUTURES", "ETF"], p=[0.4, 0.3, 0.1, 0.1, 0.1])
        securities.append({
            "security_id": f"SEC{i+1:04d}",
            "isin": f"US{fake.pystr(min_chars=10, max_chars=10).upper()}",
            "ticker": fake.pystr(min_chars=4, max_chars=4).upper(),
            "name": fake.company(),
            "security_type": sec_type,
            "currency": np.random.choice(["USD", "EUR", "GBP", "JPY"], p=[0.6, 0.2, 0.1, 0.1]),
            "sector": np.random.choice(["Technology", "Finance", "Healthcare", "Energy", "Consumer"]),
            "exchange": np.random.choice(["NYSE", "NASDAQ", "LSE", "TSE"]),
        })
    return pd.DataFrame(securities)


def generate_market_data(securities_df: pd.DataFrame) -> pd.DataFrame:
    """Generate market data."""
    market_data = []
    for _, sec in securities_df.iterrows():
        base_price = np.random.uniform(10, 500)
        market_data.append({
            "security_id": sec["security_id"],
            "price_date": datetime.now().strftime("%Y-%m-%d"),
            "open_price": round(base_price * np.random.uniform(0.98, 1.02), 2),
            "high_price": round(base_price * np.random.uniform(1.01, 1.05), 2),
            "low_price": round(base_price * np.random.uniform(0.95, 0.99), 2),
            "close_price": round(base_price, 2),
            "volume": int(np.random.uniform(100000, 10000000)),
            "vwap": round(base_price * np.random.uniform(0.99, 1.01), 2),
        })
    return pd.DataFrame(market_data)


def generate_positions(securities_df: pd.DataFrame, n_funds: int = 5) -> pd.DataFrame:
    """Generate position data."""
    positions = []
    funds = [f"FUND_{chr(65+i)}" for i in range(n_funds)]
    
    for fund in funds:
        n_positions = np.random.randint(10, 30)
        selected_secs = securities_df.sample(n=n_positions)
        for _, sec in selected_secs.iterrows():
            quantity = int(np.random.uniform(-10000, 50000))
            if quantity == 0:
                quantity = 1000
            positions.append({
                "position_id": f"POS{len(positions)+1:06d}",
                "fund_id": fund,
                "security_id": sec["security_id"],
                "position_date": datetime.now().strftime("%Y-%m-%d"),
                "quantity": quantity,
                "cost_basis": round(abs(quantity) * np.random.uniform(10, 200), 2),
            })
    return pd.DataFrame(positions)


def generate_trades(securities_df: pd.DataFrame, n_trades: int = 200) -> pd.DataFrame:
    """Generate trade data."""
    trades = []
    for i in range(n_trades):
        sec = securities_df.sample(n=1).iloc[0]
        trade_date = datetime.now() - timedelta(days=np.random.randint(0, 30))
        quantity = int(np.random.uniform(100, 10000))
        price = np.random.uniform(10, 500)
        trades.append({
            "trade_id": f"TRD{i+1:08d}",
            "trade_date": trade_date.strftime("%Y-%m-%d"),
            "trade_time": fake.time(),
            "security_id": sec["security_id"],
            "side": np.random.choice(["BUY", "SELL"]),
            "quantity": quantity,
            "price": round(price, 2),
            "notional": round(quantity * price, 2),
            "counterparty_id": f"CP{np.random.randint(1, 20):03d}",
            "status": np.random.choice(["FILLED", "PARTIAL", "PENDING"], p=[0.8, 0.15, 0.05]),
        })
    return pd.DataFrame(trades)


def generate_counterparties(n: int = 20) -> pd.DataFrame:
    """Generate counterparty data."""
    counterparties = []
    for i in range(n):
        counterparties.append({
            "counterparty_id": f"CP{i+1:03d}",
            "name": fake.company(),
            "lei": fake.pystr(min_chars=20, max_chars=20).upper(),
            "country": fake.country_code(),
            "credit_rating": np.random.choice(["AAA", "AA", "A", "BBB", "BB", "B"]),
            "credit_limit": int(np.random.uniform(1000000, 100000000)),
            "risk_weight": np.random.choice([0.0, 0.2, 0.5, 1.0]),
        })
    return pd.DataFrame(counterparties)


# =============================================================================
# TRANSFORMATION FUNCTIONS
# =============================================================================

def enrich_positions(
    positions_df: pd.DataFrame,
    securities_df: pd.DataFrame,
    market_data_df: pd.DataFrame,
) -> pd.DataFrame:
    """Enrich positions with security details and market values."""
    # Join positions with securities
    enriched = positions_df.merge(
        securities_df[["security_id", "ticker", "name", "security_type", "sector"]],
        on="security_id",
        how="left",
    )
    
    # Join with market data
    enriched = enriched.merge(
        market_data_df[["security_id", "close_price"]],
        on="security_id",
        how="left",
    )
    
    # Calculate market value and P&L
    enriched["market_value"] = enriched["quantity"] * enriched["close_price"]
    enriched["unrealized_pnl"] = enriched["market_value"] - enriched["cost_basis"]
    enriched["pnl_percent"] = (enriched["unrealized_pnl"] / enriched["cost_basis"]) * 100
    
    return enriched


def calculate_daily_pnl(enriched_positions: pd.DataFrame) -> pd.DataFrame:
    """Calculate daily P&L by fund."""
    pnl = enriched_positions.groupby("fund_id").agg({
        "market_value": "sum",
        "cost_basis": "sum",
        "unrealized_pnl": "sum",
        "quantity": lambda x: (x > 0).sum(),  # Long positions
    }).reset_index()
    
    pnl.columns = ["fund_id", "total_market_value", "total_cost_basis", "total_unrealized_pnl", "long_positions"]
    pnl["pnl_date"] = datetime.now().strftime("%Y-%m-%d")
    pnl["pnl_percent"] = (pnl["total_unrealized_pnl"] / pnl["total_cost_basis"]) * 100
    
    return pnl


def calculate_risk_exposure(enriched_positions: pd.DataFrame) -> pd.DataFrame:
    """Calculate risk exposure by sector."""
    exposure = enriched_positions.groupby("sector").agg({
        "market_value": "sum",
        "unrealized_pnl": "sum",
        "position_id": "count",
    }).reset_index()
    
    exposure.columns = ["sector", "total_exposure", "sector_pnl", "position_count"]
    exposure["exposure_date"] = datetime.now().strftime("%Y-%m-%d")
    exposure["exposure_percent"] = (exposure["total_exposure"] / exposure["total_exposure"].sum()) * 100
    
    return exposure


def calculate_trade_analytics(
    trades_df: pd.DataFrame,
    counterparties_df: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate trade analytics with counterparty enrichment."""
    analytics = trades_df.merge(
        counterparties_df[["counterparty_id", "name", "credit_rating", "risk_weight"]],
        on="counterparty_id",
        how="left",
    )
    
    analytics = analytics.rename(columns={"name": "counterparty_name"})
    analytics["risk_weighted_notional"] = analytics["notional"] * analytics["risk_weight"]
    
    return analytics


# =============================================================================
# MAIN PIPELINE
# =============================================================================

def run_pipeline():
    """Run the enhanced ETL pipeline."""
    
    console.print(Panel.fit(
        "[bold blue]Enhanced ETL Pipeline with Full Metadata[/bold blue]\n"
        "Demonstrating CSV config, BCBS 239 DQ, profiling, and audit logging",
        border_style="blue",
    ))
    
    # Initialize components
    client = DataHubClient()
    audit = get_audit_logger(log_dir="./audit_logs")
    config = ConfigLoader("./config")
    dq_checker = DataQualityChecker()
    profiler = DatasetProfiler()
    
    # Test connection
    if not client.is_connected:
        console.print("[red]DataHub not connected. Start with: datahub docker quickstart[/red]")
        return
    
    # Load configuration
    console.print("\n[bold]Loading Configuration from CSV files...[/bold]")
    config.load_all()
    console.print(config.summary())
    
    # Start pipeline run
    run_id = client.start_run("hedge_fund_etl_enhanced")
    audit.log_pipeline_start("hedge_fund_etl_enhanced", run_id)
    start_time = datetime.now()
    
    try:
        # =====================================================================
        # STEP 1: Generate Source Data
        # =====================================================================
        console.print("\n[bold cyan]Step 1: Generating Source Data[/bold cyan]")
        
        securities_df = generate_securities(50)
        market_data_df = generate_market_data(securities_df)
        positions_df = generate_positions(securities_df)
        trades_df = generate_trades(securities_df, 200)
        counterparties_df = generate_counterparties(20)
        
        console.print(f"  Securities: {len(securities_df)} rows")
        console.print(f"  Market Data: {len(market_data_df)} rows")
        console.print(f"  Positions: {len(positions_df)} rows")
        console.print(f"  Trades: {len(trades_df)} rows")
        console.print(f"  Counterparties: {len(counterparties_df)} rows")
        
        # =====================================================================
        # STEP 2: Register Source Datasets with Full Metadata
        # =====================================================================
        console.print("\n[bold cyan]Step 2: Registering Source Datasets[/bold cyan]")
        
        source_datasets = [
            ("securities.csv", securities_df),
            ("market_data.csv", market_data_df),
            ("positions.csv", positions_df),
            ("trades.csv", trades_df),
            ("counterparties.csv", counterparties_df),
        ]
        
        for name, df in source_datasets:
            console.print(f"\n  Registering [green]{name}[/green]...")
            
            # Use emit_metadata for comprehensive registration
            result = client.emit_metadata(
                dataset=name,
                df=df,
                emit_profile=True,
                run_dq_checks=True,
                use_config=True,
                config_dir="./config",
            )
            
            # Log to audit
            audit.log_dataset_registered(
                dataset=name,
                row_count=len(df),
                column_count=len(df.columns),
                dq_score=result.get("dq_score"),
            )
            
            console.print(f"    Profile: {'✓' if result['profile_emitted'] else '✗'}")
            console.print(f"    DQ Score: {result.get('dq_score', 'N/A'):.1f}%" if result.get('dq_score') else "    DQ: N/A")
        
        # =====================================================================
        # STEP 3: Transform Data
        # =====================================================================
        console.print("\n[bold cyan]Step 3: Transforming Data[/bold cyan]")
        
        # Enriched positions
        enriched_positions = enrich_positions(positions_df, securities_df, market_data_df)
        console.print(f"  Enriched Positions: {len(enriched_positions)} rows")
        
        # Daily P&L
        daily_pnl = calculate_daily_pnl(enriched_positions)
        console.print(f"  Daily P&L: {len(daily_pnl)} rows")
        
        # Risk exposure
        risk_exposure = calculate_risk_exposure(enriched_positions)
        console.print(f"  Risk Exposure: {len(risk_exposure)} rows")
        
        # Trade analytics
        trade_analytics = calculate_trade_analytics(trades_df, counterparties_df)
        console.print(f"  Trade Analytics: {len(trade_analytics)} rows")
        
        # =====================================================================
        # STEP 4: Register Derived Datasets with Lineage
        # =====================================================================
        console.print("\n[bold cyan]Step 4: Registering Derived Datasets with Lineage[/bold cyan]")
        
        derived_datasets = [
            {
                "name": "enriched_positions.csv",
                "df": enriched_positions,
                "sources": ["positions.csv", "securities.csv", "market_data.csv"],
                "transformation": "JOIN positions + securities + market_data; calculate market_value and unrealized_pnl",
            },
            {
                "name": "daily_pnl.csv",
                "df": daily_pnl,
                "sources": ["enriched_positions.csv"],
                "transformation": "GROUP BY fund_id; SUM market_value, cost_basis, unrealized_pnl",
            },
            {
                "name": "risk_exposure.csv",
                "df": risk_exposure,
                "sources": ["enriched_positions.csv"],
                "transformation": "GROUP BY sector; calculate exposure metrics",
            },
            {
                "name": "trade_analytics.csv",
                "df": trade_analytics,
                "sources": ["trades.csv", "counterparties.csv"],
                "transformation": "JOIN trades + counterparties; calculate risk_weighted_notional",
            },
        ]
        
        for ds in derived_datasets:
            console.print(f"\n  Registering [green]{ds['name']}[/green]...")
            
            result = client.emit_metadata(
                dataset=ds["name"],
                df=ds["df"],
                sources=ds["sources"],
                transformation=ds["transformation"],
                emit_profile=True,
                run_dq_checks=True,
                use_config=True,
            )
            
            # Log lineage
            audit.log_lineage_created(
                sources=ds["sources"],
                target=ds["name"],
                transformation=ds["transformation"],
            )
            
            console.print(f"    Sources: {ds['sources']}")
            console.print(f"    Lineage: ✓")
            console.print(f"    DQ Score: {result.get('dq_score', 'N/A'):.1f}%" if result.get('dq_score') else "    DQ: N/A")
        
        # =====================================================================
        # STEP 5: Run Additional BCBS 239 Data Quality Checks
        # =====================================================================
        console.print("\n[bold cyan]Step 5: BCBS 239 Data Quality Analysis[/bold cyan]")
        
        # Detailed DQ checks on key datasets
        key_datasets = [
            ("positions.csv", positions_df, ["position_id"], ["position_date"], None),
            ("trades.csv", trades_df, ["trade_id"], ["trade_date"], ["price", "notional"]),
            ("enriched_positions.csv", enriched_positions, ["position_id"], [], ["market_value", "unrealized_pnl"]),
        ]
        
        dq_table = Table(title="BCBS 239 Data Quality Summary")
        dq_table.add_column("Dataset", style="cyan")
        dq_table.add_column("Overall", justify="right")
        dq_table.add_column("Completeness", justify="right")
        dq_table.add_column("Uniqueness", justify="right")
        dq_table.add_column("Validity", justify="right")
        dq_table.add_column("Status", justify="center")
        
        for name, df, id_cols, date_cols, num_cols in key_datasets:
            report = dq_checker.run_standard_checks(
                df, name,
                id_columns=id_cols,
                date_columns=date_cols,
                numeric_columns=num_cols,
            )
            
            # Get dimension scores
            completeness = report.dimension_scores.get("completeness", 100)
            uniqueness = report.dimension_scores.get("uniqueness", 100)
            validity = report.dimension_scores.get("validity", 100)
            
            status = "✓ PASS" if report.passed else "✗ FAIL"
            status_style = "green" if report.passed else "red"
            
            dq_table.add_row(
                name,
                f"{report.overall_score:.1f}%",
                f"{completeness:.1f}%",
                f"{uniqueness:.1f}%",
                f"{validity:.1f}%",
                f"[{status_style}]{status}[/{status_style}]",
            )
            
            # Emit assertions for each dimension with detailed metrics
            for dim, score in report.dimension_scores.items():
                # Get dimension results for detailed counts
                dim_results = [r for r in report.results if r.dimension.value == dim]
                total_checks = len(dim_results)
                passed_checks = sum(1 for r in dim_results if r.passed)
                failed_checks = total_checks - passed_checks
                
                # Get total rows from first result
                total_rows = dim_results[0].total_count if dim_results else len(df)
                failed_rows = sum(r.failed_count for r in dim_results)
                
                # Collect sample failures
                sample_failures = []
                for r in dim_results:
                    if r.sample_failures:
                        sample_failures.extend(r.sample_failures[:3])
                
                client.emit_assertion(
                    assertion_id=f"{name}_{dim}",
                    dataset=name,
                    passed=score >= 95,
                    message=f"BCBS 239 {dim.upper()}: {passed_checks}/{total_checks} rules passed, {total_rows - failed_rows}/{total_rows} rows valid ({score:.1f}%)",
                    description=f"[BCBS 239 - {dim.upper()}] {dim.title()} dimension - all rules must pass with >= 95% compliance",
                    dimension=dim,
                    total_rows=total_rows,
                    passed_rows=total_rows - failed_rows,
                    failed_rows=failed_rows,
                    score=score,
                    threshold=95.0,
                    sample_failures=sample_failures[:10] if sample_failures else None,
                )
                
                # Log assertion
                audit.log_assertion(
                    dataset=name,
                    assertion_id=f"{dim}",
                    passed=score >= 95,
                    score=score,
                )
        
        console.print(dq_table)
        
        # =====================================================================
        # STEP 6: Save Data Files
        # =====================================================================
        console.print("\n[bold cyan]Step 6: Saving Data Files[/bold cyan]")
        
        all_datasets = source_datasets + [(ds["name"], ds["df"]) for ds in derived_datasets]
        for name, df in all_datasets:
            path = DATA_DIR / name
            df.to_csv(path, index=False)
            console.print(f"  Saved: {path}")
        
        # =====================================================================
        # COMPLETE PIPELINE
        # =====================================================================
        duration = (datetime.now() - start_time).total_seconds()
        client.end_run()
        
        audit.log_pipeline_complete(
            pipeline_name="hedge_fund_etl_enhanced",
            run_id=run_id,
            duration_ms=int(duration * 1000),
            success=True,
        )
        
        # Final summary
        console.print(Panel.fit(
            f"[bold green]Pipeline Complete![/bold green]\n\n"
            f"Run ID: {run_id}\n"
            f"Duration: {duration:.2f}s\n"
            f"Datasets: {len(all_datasets)}\n"
            f"Source: {len(source_datasets)} | Derived: {len(derived_datasets)}\n\n"
            f"View in DataHub: http://localhost:9002",
            border_style="green",
        ))
        
        # Print audit statistics
        console.print("\n[bold]Audit Log Statistics:[/bold]")
        stats = audit.get_statistics()
        console.print(f"  Total Entries: {stats['total_entries']}")
        console.print(f"  Success Rate: {stats['success_rate']:.1f}%")
        console.print(f"  By Action: {dict(list(stats['by_action'].items())[:5])}")
        
        # Flush audit logs
        audit.flush()
        console.print(f"  Audit logs saved to: ./audit_logs/")
        
    except Exception as e:
        duration = (datetime.now() - start_time).total_seconds()
        audit.log_pipeline_complete(
            pipeline_name="hedge_fund_etl_enhanced",
            run_id=run_id,
            duration_ms=int(duration * 1000),
            success=False,
            error=str(e),
        )
        audit.flush()
        console.print(f"[red]Pipeline failed: {e}[/red]")
        raise


if __name__ == "__main__":
    run_pipeline()
