"""
Generate sample multi-asset hedge fund data for DataHub demo.

Creates realistic fake data for:
- securities.csv: Instrument master (equities, bonds, FX, derivatives, commodities)
- market_data.csv: Daily prices, yields, FX rates
- positions.csv: Current holdings by fund/strategy
- trades.csv: Trade execution history
- counterparties.csv: Prime brokers, custodians, counterparties

Usage:
    python pipelines/generate_sample_data.py
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from faker import Faker
from datetime import datetime, timedelta
import random
import numpy as np
from rich.console import Console
from rich.table import Table

from config.settings import (
    RAW_DATA_DIR,
)

console = Console()
fake = Faker()
Faker.seed(42)
random.seed(42)
np.random.seed(42)


# Asset class definitions
ASSET_CLASSES = {
    "Equity": {
        "instruments": [
            ("AAPL", "Apple Inc", "US", "Technology"),
            ("MSFT", "Microsoft Corp", "US", "Technology"),
            ("GOOGL", "Alphabet Inc", "US", "Technology"),
            ("JPM", "JPMorgan Chase", "US", "Financials"),
            ("GS", "Goldman Sachs", "US", "Financials"),
            ("XOM", "Exxon Mobil", "US", "Energy"),
            ("JNJ", "Johnson & Johnson", "US", "Healthcare"),
            ("NESN", "Nestle SA", "CH", "Consumer Staples"),
            ("HSBA", "HSBC Holdings", "GB", "Financials"),
            ("7203", "Toyota Motor", "JP", "Consumer Discretionary"),
            ("MC", "LVMH", "FR", "Consumer Discretionary"),
            ("SHEL", "Shell PLC", "GB", "Energy"),
        ],
        "price_range": (50, 500),
    },
    "Fixed Income": {
        "instruments": [
            ("UST10Y", "US Treasury 10Y", "US", "Government"),
            ("UST2Y", "US Treasury 2Y", "US", "Government"),
            ("UST30Y", "US Treasury 30Y", "US", "Government"),
            ("BUND10Y", "German Bund 10Y", "DE", "Government"),
            ("JGB10Y", "Japan JGB 10Y", "JP", "Government"),
            ("GILT10Y", "UK Gilt 10Y", "GB", "Government"),
            ("AAPL_BOND", "Apple 3.5% 2028", "US", "Corporate IG"),
            ("GS_BOND", "Goldman 4.0% 2030", "US", "Corporate IG"),
            ("HY_ETF", "High Yield ETF", "US", "Corporate HY"),
        ],
        "price_range": (95, 105),
    },
    "FX": {
        "instruments": [
            ("EURUSD", "Euro/US Dollar", "G10", "Major"),
            ("GBPUSD", "British Pound/Dollar", "G10", "Major"),
            ("USDJPY", "US Dollar/Yen", "G10", "Major"),
            ("USDCHF", "US Dollar/Swiss Franc", "G10", "Major"),
            ("AUDUSD", "Australian Dollar/USD", "G10", "Commodity"),
            ("USDCAD", "US Dollar/Canadian", "G10", "Commodity"),
            ("USDMXN", "US Dollar/Mexican Peso", "EM", "LatAm"),
            ("USDBRL", "US Dollar/Brazilian Real", "EM", "LatAm"),
            ("USDCNY", "US Dollar/Chinese Yuan", "EM", "Asia"),
        ],
        "price_range": (0.5, 150),
    },
    "Derivatives": {
        "instruments": [
            ("SPX_CALL", "S&P 500 Call Option", "US", "Index Option"),
            ("SPX_PUT", "S&P 500 Put Option", "US", "Index Option"),
            ("ES_FUT", "E-mini S&P 500 Future", "US", "Index Future"),
            ("VIX_FUT", "VIX Future", "US", "Volatility"),
            ("AAPL_CALL", "Apple Call Option", "US", "Equity Option"),
            ("EUR_FUT", "Euro FX Future", "US", "FX Future"),
            ("CDS_IG", "IG CDS Index", "US", "Credit Derivative"),
            ("IRS_5Y", "5Y Interest Rate Swap", "US", "Rate Swap"),
        ],
        "price_range": (1, 100),
    },
    "Commodities": {
        "instruments": [
            ("GC", "Gold Futures", "CMX", "Precious Metals"),
            ("SI", "Silver Futures", "CMX", "Precious Metals"),
            ("CL", "Crude Oil WTI", "NYM", "Energy"),
            ("NG", "Natural Gas", "NYM", "Energy"),
            ("ZC", "Corn Futures", "CBT", "Agriculture"),
            ("ZW", "Wheat Futures", "CBT", "Agriculture"),
            ("HG", "Copper Futures", "CMX", "Base Metals"),
        ],
        "price_range": (10, 2000),
    },
}

FUNDS = [
    ("ALPHA_EQUITY", "Alpha Equity Long/Short", "Equity L/S"),
    ("MACRO_GLOBAL", "Global Macro Fund", "Global Macro"),
    ("CREDIT_OPP", "Credit Opportunities", "Credit"),
    ("QUANT_MULTI", "Quantitative Multi-Strategy", "Quant"),
    ("EVENT_DRIVEN", "Event Driven Fund", "Event Driven"),
]

STRATEGIES = [
    "Long", "Short", "Hedge", "Basis Trade", "Carry", 
    "Momentum", "Mean Reversion", "Arbitrage", "Tactical",
]

COUNTERPARTIES = [
    ("GS_PB", "Goldman Sachs", "Prime Broker"),
    ("MS_PB", "Morgan Stanley", "Prime Broker"),
    ("JPM_PB", "JP Morgan", "Prime Broker"),
    ("BNY_CUST", "BNY Mellon", "Custodian"),
    ("SS_CUST", "State Street", "Custodian"),
    ("BBG_DATA", "Bloomberg", "Data Vendor"),
    ("REU_DATA", "Refinitiv", "Data Vendor"),
    ("ICE_CLR", "ICE Clear", "Clearing House"),
    ("CME_CLR", "CME Clearing", "Clearing House"),
]


def generate_securities() -> pd.DataFrame:
    """Generate instrument master data."""
    console.print("[blue]Generating securities master...[/blue]")
    
    securities = []
    sec_id = 1
    
    for asset_class, config in ASSET_CLASSES.items():
        for ticker, name, country, sector in config["instruments"]:
            securities.append({
                "security_id": f"SEC-{sec_id:05d}",
                "ticker": ticker,
                "security_name": name,
                "asset_class": asset_class,
                "sub_asset_class": sector,
                "country": country,
                "currency": "USD" if country == "US" else 
                           {"GB": "GBP", "JP": "JPY", "CH": "CHF", "DE": "EUR", "FR": "EUR"}.get(country, "USD"),
                "exchange": fake.random_element(["NYSE", "NASDAQ", "LSE", "TSE", "CME", "ICE", "OTC"]),
                "isin": f"{country}{''.join(random.choices('0123456789ABCDEF', k=10))}",
                "sedol": ''.join(random.choices('0123456789BCDFGHJKLMNPQRSTVWXYZ', k=7)),
                "is_active": True,
                "created_date": fake.date_between(start_date="-5y", end_date="-1y").isoformat(),
            })
            sec_id += 1
    
    df = pd.DataFrame(securities)
    console.print(f"[green]✓ Generated {len(df)} securities[/green]")
    return df


def generate_market_data(securities_df: pd.DataFrame) -> pd.DataFrame:
    """Generate daily market data (prices, FX rates)."""
    console.print("[blue]Generating market data...[/blue]")
    
    market_data = []
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=30)
    
    for _, sec in securities_df.iterrows():
        asset_class = sec["asset_class"]
        price_range = ASSET_CLASSES[asset_class]["price_range"]
        
        if asset_class == "FX":
            base_price = {
                "EURUSD": 1.08, "GBPUSD": 1.26, "USDJPY": 150.0,
                "USDCHF": 0.88, "AUDUSD": 0.65, "USDCAD": 1.36,
                "USDMXN": 17.2, "USDBRL": 4.95, "USDCNY": 7.25,
            }.get(sec["ticker"], random.uniform(0.5, 2.0))
        else:
            base_price = random.uniform(*price_range)
        
        current_date = start_date
        last_price = base_price
        
        while current_date <= end_date:
            if current_date.weekday() < 5:
                daily_return = np.random.normal(0.0002, 0.015)
                last_price = last_price * (1 + daily_return)
                
                market_data.append({
                    "security_id": sec["security_id"],
                    "ticker": sec["ticker"],
                    "asset_class": asset_class,
                    "price_date": current_date.isoformat(),
                    "close_price": round(last_price, 4),
                    "open_price": round(last_price * (1 + np.random.normal(0, 0.002)), 4),
                    "high_price": round(last_price * (1 + abs(np.random.normal(0, 0.005))), 4),
                    "low_price": round(last_price * (1 - abs(np.random.normal(0, 0.005))), 4),
                    "volume": random.randint(100000, 10000000) if asset_class == "Equity" else None,
                    "bid_price": round(last_price * 0.9999, 4),
                    "ask_price": round(last_price * 1.0001, 4),
                    "source": random.choice(["Bloomberg", "Refinitiv", "ICE", "Exchange"]),
                })
            
            current_date += timedelta(days=1)
    
    df = pd.DataFrame(market_data)
    console.print(f"[green]✓ Generated {len(df)} market data points[/green]")
    return df


def generate_positions(securities_df: pd.DataFrame) -> pd.DataFrame:
    """Generate current positions by fund and strategy."""
    console.print("[blue]Generating positions...[/blue]")
    
    positions = []
    pos_id = 1
    
    for fund_id, fund_name, fund_type in FUNDS:
        num_positions = random.randint(15, 30)
        selected_securities = securities_df.sample(n=min(num_positions, len(securities_df)))
        
        for _, sec in selected_securities.iterrows():
            quantity = random.randint(-50000, 100000)
            if quantity == 0:
                quantity = random.choice([-1000, 1000])
            
            avg_cost = random.uniform(50, 500)
            
            positions.append({
                "position_id": f"POS-{pos_id:06d}",
                "fund_id": fund_id,
                "fund_name": fund_name,
                "strategy": random.choice(STRATEGIES),
                "security_id": sec["security_id"],
                "ticker": sec["ticker"],
                "asset_class": sec["asset_class"],
                "quantity": quantity,
                "avg_cost": round(avg_cost, 2),
                "cost_basis": round(quantity * avg_cost, 2),
                "currency": sec["currency"],
                "position_date": datetime.now().date().isoformat(),
                "trader": fake.name(),
                "desk": f"{sec['asset_class']} Desk",
                "book": f"{fund_id}_{sec['asset_class'][:3]}",
            })
            pos_id += 1
    
    df = pd.DataFrame(positions)
    console.print(f"[green]✓ Generated {len(df)} positions[/green]")
    return df


def generate_trades(securities_df: pd.DataFrame) -> pd.DataFrame:
    """Generate trade execution history."""
    console.print("[blue]Generating trades...[/blue]")
    
    trades = []
    
    for i in range(1, 501):
        sec = securities_df.sample(n=1).iloc[0]
        fund = random.choice(FUNDS)
        counterparty = random.choice(COUNTERPARTIES[:5])
        
        trade_date = fake.date_time_between(start_date="-30d", end_date="now")
        quantity = random.randint(100, 10000) * random.choice([1, -1])
        price = random.uniform(50, 500)
        
        trades.append({
            "trade_id": f"TRD-{i:07d}",
            "trade_date": trade_date.strftime("%Y-%m-%d"),
            "trade_time": trade_date.strftime("%H:%M:%S"),
            "settlement_date": (trade_date + timedelta(days=2)).strftime("%Y-%m-%d"),
            "fund_id": fund[0],
            "fund_name": fund[1],
            "security_id": sec["security_id"],
            "ticker": sec["ticker"],
            "asset_class": sec["asset_class"],
            "side": "BUY" if quantity > 0 else "SELL",
            "quantity": abs(quantity),
            "price": round(price, 4),
            "notional": round(abs(quantity) * price, 2),
            "currency": sec["currency"],
            "counterparty_id": counterparty[0],
            "counterparty_name": counterparty[1],
            "execution_venue": random.choice(["NYSE", "NASDAQ", "BATS", "IEX", "OTC", "Dark Pool"]),
            "order_type": random.choice(["Market", "Limit", "VWAP", "TWAP", "Iceberg"]),
            "status": random.choice(["Filled", "Filled", "Filled", "Partial", "Cancelled"]),
            "trader": fake.name(),
            "commission": round(abs(quantity) * price * 0.0002, 2),
        })
    
    df = pd.DataFrame(trades)
    console.print(f"[green]✓ Generated {len(df)} trades[/green]")
    return df


def generate_counterparties() -> pd.DataFrame:
    """Generate counterparty master data."""
    console.print("[blue]Generating counterparties...[/blue]")
    
    counterparties = []
    for cp_id, name, cp_type in COUNTERPARTIES:
        counterparties.append({
            "counterparty_id": cp_id,
            "counterparty_name": name,
            "counterparty_type": cp_type,
            "lei": ''.join(random.choices('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ', k=20)),
            "country": random.choice(["US", "GB", "DE", "CH"]),
            "credit_rating": random.choice(["AAA", "AA+", "AA", "A+", "A"]),
            "is_active": True,
            "onboarding_date": fake.date_between(start_date="-10y", end_date="-1y").isoformat(),
        })
    
    df = pd.DataFrame(counterparties)
    console.print(f"[green]✓ Generated {len(df)} counterparties[/green]")
    return df


def save_datasets(**dataframes):
    """Save all datasets to CSV files."""
    console.print("\n[blue]Saving datasets to CSV...[/blue]")
    
    for name, df in dataframes.items():
        path = RAW_DATA_DIR / f"{name}.csv"
        df.to_csv(path, index=False)
        console.print(f"[green]✓ Saved {path.name} ({len(df)} rows)[/green]")


def print_summary(**dataframes):
    """Print a summary table of generated data."""
    console.print("\n[bold]📊 Data Generation Summary[/bold]\n")
    
    table = Table(title="Generated Hedge Fund Datasets")
    table.add_column("Dataset", style="cyan")
    table.add_column("Rows", justify="right", style="green")
    table.add_column("Columns", justify="right", style="yellow")
    table.add_column("Description")
    
    descriptions = {
        "securities": "Instrument master (equities, bonds, FX, derivatives)",
        "market_data": "Daily prices, yields, FX rates",
        "positions": "Current holdings by fund/strategy",
        "trades": "Trade execution history",
        "counterparties": "Prime brokers, custodians, vendors",
    }
    
    for name, df in dataframes.items():
        table.add_row(
            f"{name}.csv",
            str(len(df)),
            str(len(df.columns)),
            descriptions.get(name, ""),
        )
    
    console.print(table)


def main():
    """Main entry point for data generation."""
    console.print("\n[bold blue]🏦 Hedge Fund Data Generator[/bold blue]\n")
    console.print(f"Output directory: {RAW_DATA_DIR}\n")
    
    # Generate all datasets
    securities_df = generate_securities()
    market_data_df = generate_market_data(securities_df)
    positions_df = generate_positions(securities_df)
    trades_df = generate_trades(securities_df)
    counterparties_df = generate_counterparties()
    
    # Save to CSV
    save_datasets(
        securities=securities_df,
        market_data=market_data_df,
        positions=positions_df,
        trades=trades_df,
        counterparties=counterparties_df,
    )
    
    # Print summary
    print_summary(
        securities=securities_df,
        market_data=market_data_df,
        positions=positions_df,
        trades=trades_df,
        counterparties=counterparties_df,
    )
    
    console.print("\n[bold green]✅ Data generation complete![/bold green]")
    console.print(f"[dim]Files saved to: {RAW_DATA_DIR}[/dim]\n")
    
    return securities_df, market_data_df, positions_df, trades_df, counterparties_df


if __name__ == "__main__":
    main()
