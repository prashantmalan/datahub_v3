"""
DataHub Demo Runner

Master script that orchestrates the complete demo:
1. Check prerequisites (Docker, DataHub)
2. Generate sample data
3. Run ETL pipeline with lineage emission
4. Setup governance (domains, tags, glossary, ownership)
5. Display demo walkthrough guide

Usage:
    python run_demo.py           # Run full demo
    python run_demo.py --step 1  # Run specific step
    python run_demo.py --check   # Check prerequisites only
"""
import sys
from pathlib import Path
import subprocess
import time
import argparse
import webbrowser

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Confirm
from rich.markdown import Markdown

from config.settings import DATAHUB_GMS_URL, DATAHUB_FRONTEND_URL

console = Console()


def check_docker():
    """Check if Docker is running."""
    try:
        result = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def check_datahub_running():
    """Check if DataHub is accessible."""
    import urllib.request
    import urllib.error
    
    try:
        response = urllib.request.urlopen(DATAHUB_GMS_URL + "/health", timeout=5)
        return response.status == 200
    except (urllib.error.URLError, Exception):
        return False


def check_python_packages():
    """Check if required packages are installed."""
    required = ["pandas", "faker", "rich", "datahub"]
    missing = []
    
    for package in required:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    return missing


def display_prerequisites():
    """Display and check prerequisites."""
    console.print(Panel("[bold]Checking Prerequisites[/bold]", style="blue"))
    
    checks = []
    
    # Docker
    docker_ok = check_docker()
    checks.append(("Docker Desktop running", docker_ok))
    
    # Python packages
    missing = check_python_packages()
    packages_ok = len(missing) == 0
    checks.append(("Python packages installed", packages_ok))
    
    # DataHub
    datahub_ok = check_datahub_running()
    checks.append(("DataHub running", datahub_ok))
    
    # Display results
    table = Table()
    table.add_column("Requirement", style="cyan")
    table.add_column("Status", justify="center")
    
    for check_name, status in checks:
        status_str = "[green]✓[/green]" if status else "[red]✗[/red]"
        table.add_row(check_name, status_str)
    
    console.print(table)
    console.print()
    
    # Show fixes for failed checks
    if not docker_ok:
        console.print("[yellow]→ Start Docker Desktop[/yellow]")
    
    if not packages_ok:
        console.print(f"[yellow]→ Run: pip install -r requirements.txt[/yellow]")
        console.print(f"[dim]  Missing: {', '.join(missing)}[/dim]")
    
    if not datahub_ok:
        console.print("[yellow]→ Start DataHub: datahub docker quickstart[/yellow]")
        console.print("[dim]  This takes 3-5 minutes on first run[/dim]")
    
    all_ok = all(status for _, status in checks)
    return all_ok


def step_0_start_datahub():
    """Start DataHub using Docker quickstart."""
    console.print(Panel("[bold]Step 0: Start DataHub[/bold]", style="blue"))
    
    if check_datahub_running():
        console.print("[green]✓ DataHub is already running[/green]")
        return True
    
    console.print("Starting DataHub (this may take 3-5 minutes)...")
    console.print("[dim]Run in a separate terminal: datahub docker quickstart[/dim]")
    
    # We can't run this directly as it takes a long time
    # Provide instructions instead
    console.print("\n[yellow]Please run the following command in a separate terminal:[/yellow]")
    console.print("[bold]  datahub docker quickstart[/bold]")
    console.print("\n[dim]Once DataHub is running, re-run this script.[/dim]")
    
    return False


def step_1_generate_data():
    """Generate sample data."""
    console.print(Panel("[bold]Step 1: Generate Sample Data[/bold]", style="blue"))
    
    from pipelines.generate_sample_data import main as generate_main
    generate_main()


def step_2_run_pipeline():
    """Run ETL pipeline with lineage emission."""
    console.print(Panel("[bold]Step 2: Run ETL Pipeline[/bold]", style="blue"))
    
    from pipelines.etl_pipeline import ETLPipeline
    pipeline = ETLPipeline(emit_to_datahub=True)
    pipeline.run()


def step_3_setup_governance():
    """Setup governance features."""
    console.print(Panel("[bold]Step 3: Setup Governance[/bold]", style="blue"))
    
    from pipelines.setup_governance import GovernanceSetup
    setup = GovernanceSetup()
    setup.run()


def display_demo_guide():
    """Display the demo walkthrough guide."""
    guide = """
# 🎯 DataHub Demo Walkthrough

## Opening DataHub
Open your browser to: **http://localhost:9002**
Login: `datahub` / `datahub`

---

## Demo Scenarios

### 1️⃣ Data Discovery (5 min)
**Persona: Business Analyst**

- Type "customer" in search bar → find relevant datasets
- Click on `customers.csv` → view schema and metadata
- Show the **Domain** badge (Customer domain)
- Point out **Tags** (pii, sensitive, raw-data)
- Show **Ownership** (who to contact)

**Key Message:** "Analysts can easily find and understand data without asking around"

---

### 2️⃣ Data Lineage (5 min)
**Persona: Data Engineer**

- Navigate to `daily_sales_summary.csv`
- Click **Lineage** tab
- Show the visual graph: raw → enriched → summary
- Expand `enriched_orders.csv` to show 3 upstream sources
- Discuss impact analysis: "If customers.csv schema changes, what breaks?"

**Key Message:** "We can trace data from source to dashboard"

---

### 3️⃣ Data Governance (5 min)
**Persona: Data Steward / Compliance**

- Go to **Govern** → **Glossary**
- Show business terms (Customer ID, Revenue, Profit Margin)
- Search for tag `pii` → shows all sensitive datasets
- Click on a term → see which datasets use it
- Navigate to `customers.csv` → show ownership

**Key Message:** "We know where sensitive data lives and who's responsible"

---

### 4️⃣ Data Quality (3 min)
**Persona: Data Engineer**

- Navigate to `enriched_orders.csv`
- Click **Validation** tab (or check dataset properties)
- Show assertion results (pass/fail indicators)
- Explain: "Pipeline validates data and pushes results here"

**Key Message:** "Data quality is tracked automatically"

---

### 5️⃣ Pipeline Integration (5 min)
**Persona: Data Engineer**

Show code snippet from `etl_pipeline.py`:

```python
# Emit lineage while transforming
emitter.emit_lineage(
    source_datasets=["customers.csv", "orders.csv", "products.csv"],
    target_dataset="enriched_orders.csv",
)
```

Explain: "Lineage is captured automatically when pipeline runs"

Re-run pipeline → refresh UI → show updated timestamps

**Key Message:** "Metadata stays fresh without manual intervention"

---

## Advanced Features to Mention

- **Column-level lineage**: Track field-level transformations
- **dbt integration**: Auto-import dbt models, tests, docs
- **Airflow plugin**: Capture DAG lineage automatically
- **REST API**: Programmatic access to all metadata
- **RBAC**: Role-based access control for metadata
- **Incidents**: Track data incidents and outages

---

## Q&A Preparation

| Question | Answer |
|----------|--------|
| "How is this different from a data dictionary?" | DataHub is **active** - lineage is auto-captured, metadata is always fresh |
| "Who maintains this?" | Platform team maintains DataHub; data teams own their metadata |
| "What about real databases?" | Same approach - we use recipes to ingest from Snowflake, Postgres, etc. |
| "How much effort to integrate?" | Recipes take minutes; SDK integration is ~10 lines per dataset |

---

## Closing

"DataHub gives us a **single source of truth** for:
- Where data comes from
- What it means
- Who owns it
- Whether it's trustworthy

Questions?"
"""
    
    console.print(Panel("[bold]Demo Walkthrough Guide[/bold]", style="green"))
    console.print(Markdown(guide))


def run_full_demo():
    """Run the complete demo setup."""
    console.print("\n")
    console.print(Panel.fit(
        "[bold blue]🚀 DataHub Metadata Catalog Demo[/bold blue]\n"
        "Complete setup and walkthrough",
        border_style="blue",
    ))
    console.print()
    
    # Check prerequisites
    if not display_prerequisites():
        console.print("\n[yellow]Please fix the prerequisites above and try again.[/yellow]")
        return
    
    console.print("[green]All prerequisites met![/green]\n")
    
    # Confirm before proceeding
    if not Confirm.ask("Ready to run the demo setup?"):
        return
    
    console.print()
    
    # Run steps
    step_1_generate_data()
    console.print()
    
    step_2_run_pipeline()
    console.print()
    
    step_3_setup_governance()
    console.print()
    
    # Success
    console.print(Panel.fit(
        "[bold green]🎉 Demo Setup Complete![/bold green]\n\n"
        f"DataHub UI: {DATAHUB_FRONTEND_URL}\n"
        "Login: datahub / datahub",
        border_style="green",
    ))
    
    # Offer to open browser
    if Confirm.ask("\nOpen DataHub in browser?"):
        webbrowser.open(DATAHUB_FRONTEND_URL)
    
    # Show demo guide
    if Confirm.ask("\nShow demo walkthrough guide?"):
        display_demo_guide()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="DataHub Demo Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Steps:
  0  Start DataHub (instructions)
  1  Generate sample data
  2  Run ETL pipeline
  3  Setup governance
  4  Show demo guide

Examples:
  python run_demo.py              # Full demo
  python run_demo.py --check      # Check prerequisites
  python run_demo.py --step 1     # Generate data only
  python run_demo.py --guide      # Show demo guide
        """,
    )
    parser.add_argument("--check", action="store_true", help="Check prerequisites only")
    parser.add_argument("--step", type=int, choices=[0, 1, 2, 3, 4], help="Run specific step")
    parser.add_argument("--guide", action="store_true", help="Show demo walkthrough guide")
    
    args = parser.parse_args()
    
    if args.check:
        display_prerequisites()
    elif args.guide:
        display_demo_guide()
    elif args.step is not None:
        steps = {
            0: step_0_start_datahub,
            1: step_1_generate_data,
            2: step_2_run_pipeline,
            3: step_3_setup_governance,
            4: display_demo_guide,
        }
        steps[args.step]()
    else:
        run_full_demo()


if __name__ == "__main__":
    main()
