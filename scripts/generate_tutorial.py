"""
Generate Tutorial Word Document with Screenshots.

This script captures screenshots from DataHub UI and creates
a comprehensive tutorial document in Word format.
"""
import os
import time
from pathlib import Path
from datetime import datetime

# Create screenshots directory
SCREENSHOTS_DIR = Path("./docs/screenshots")
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

print("="*60)
print("DataHub SDK Tutorial Generator")
print("="*60)

# ============================================================================
# Step 1: Capture Screenshots using Playwright
# ============================================================================
print("\n[Step 1] Capturing Screenshots...")

from playwright.sync_api import sync_playwright

def capture_screenshots():
    """Capture screenshots from DataHub UI."""
    
    screenshots = {}
    base_url = "http://localhost:9002"
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1400, "height": 900})
        page = context.new_page()
        
        # ================================================================
        # Login to DataHub
        # ================================================================
        print("  Logging in to DataHub...")
        try:
            page.goto(f"{base_url}/login", wait_until="networkidle", timeout=30000)
            time.sleep(2)
            
            # Fill in credentials (default: datahub/datahub)
            # Use type selectors since inputs don't have name attributes
            page.fill('input[type="text"]', 'datahub')
            page.fill('input[type="password"]', 'datahub')
            
            # Click Sign In button
            page.click('button:has-text("Sign In")')
            time.sleep(3)  # Wait for redirect after login
            
            print("    ✓ Login successful")
        except Exception as e:
            print(f"    ✗ Login error: {e}")
        
        # Define pages to capture
        pages_to_capture = [
            # Home page
            ("home", f"{base_url}", "DataHub Home Page"),
            
            # Search results
            ("search_datasets", f"{base_url}/search?query=*&filter_entity%3D%3DDataset", "Dataset Search"),
            
            # trades.csv - main page
            ("trades_main", f"{base_url}/dataset/urn:li:dataset:(urn:li:dataPlatform:file,trades.csv,PROD)", "trades.csv - Main"),
            
            # trades.csv - Schema
            ("trades_schema", f"{base_url}/dataset/urn:li:dataset:(urn:li:dataPlatform:file,trades.csv,PROD)/Schema", "trades.csv - Schema"),
            
            # trades.csv - Lineage
            ("trades_lineage", f"{base_url}/dataset/urn:li:dataset:(urn:li:dataPlatform:file,trades.csv,PROD)/Lineage", "trades.csv - Lineage"),
            
            # trades.csv - Stats
            ("trades_stats", f"{base_url}/dataset/urn:li:dataset:(urn:li:dataPlatform:file,trades.csv,PROD)/Stats", "trades.csv - Stats"),
            
            # trades.csv - Quality
            ("trades_quality", f"{base_url}/dataset/urn:li:dataset:(urn:li:dataPlatform:file,trades.csv,PROD)/Quality", "trades.csv - Quality"),
            
            # trades.csv - Governance
            ("trades_governance", f"{base_url}/dataset/urn:li:dataset:(urn:li:dataPlatform:file,trades.csv,PROD)/Governance", "trades.csv - Governance"),
            
            # enriched_positions - Lineage (shows data flow)
            ("enriched_lineage", f"{base_url}/dataset/urn:li:dataset:(urn:li:dataPlatform:file,enriched_positions.csv,PROD)/Lineage", "enriched_positions - Lineage"),
            
            # Runs / History
            ("ingestion_runs", f"{base_url}/ingestion", "Ingestion Runs"),
            
            # Dataset Runs / History
            ("trades_runs", f"{base_url}/dataset/urn:li:dataset:(urn:li:dataPlatform:file,trades.csv,PROD)/Runs", "trades.csv - Runs History"),
            
            # Domains
            ("domains", f"{base_url}/domain", "Domains"),
            
            # Glossary
            ("glossary", f"{base_url}/glossary", "Business Glossary"),
            
            # Settings / Access
            ("settings", f"{base_url}/settings/identities/users", "Users & Access"),
        ]
        
        for name, url, title in pages_to_capture:
            print(f"  Capturing: {title}...")
            try:
                page.goto(url, wait_until="networkidle", timeout=30000)
                time.sleep(2)  # Wait for dynamic content
                
                filepath = SCREENSHOTS_DIR / f"{name}.png"
                page.screenshot(path=str(filepath), full_page=False)
                screenshots[name] = {
                    "path": str(filepath),
                    "title": title,
                    "url": url,
                }
                print(f"    ✓ Saved: {filepath}")
            except Exception as e:
                print(f"    ✗ Error: {e}")
                screenshots[name] = None
        
        browser.close()
    
    return screenshots

screenshots = capture_screenshots()

# ============================================================================
# Step 2: Create Word Document
# ============================================================================
print("\n[Step 2] Creating Word Document...")

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE

doc = Document()

# ============================================================================
# Document Styles
# ============================================================================
def setup_styles(doc):
    """Setup document styles."""
    # Title style
    style = doc.styles['Title']
    style.font.size = Pt(28)
    style.font.bold = True
    style.font.color.rgb = RGBColor(0, 51, 102)
    
    # Heading 1
    style = doc.styles['Heading 1']
    style.font.size = Pt(18)
    style.font.bold = True
    style.font.color.rgb = RGBColor(0, 51, 102)
    
    # Heading 2
    style = doc.styles['Heading 2']
    style.font.size = Pt(14)
    style.font.bold = True
    style.font.color.rgb = RGBColor(0, 102, 153)

setup_styles(doc)

# ============================================================================
# Title Page
# ============================================================================
title = doc.add_heading('DataHub Metadata Management SDK', level=0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = subtitle.add_run('Tutorial & User Guide')
run.font.size = Pt(18)
run.font.italic = True

doc.add_paragraph()

info = doc.add_paragraph()
info.alignment = WD_ALIGN_PARAGRAPH.CENTER
info.add_run(f'Version 1.1.0\n')
info.add_run(f'Generated: {datetime.now().strftime("%B %d, %Y")}\n')
info.add_run('Hedge Fund Data Governance Demo')

doc.add_page_break()

# ============================================================================
# Table of Contents
# ============================================================================
doc.add_heading('Table of Contents', level=1)
toc_items = [
    "1. Introduction",
    "2. Getting Started",
    "3. Dataset Registration",
    "4. Data Quality (BCBS 239)",
    "5. Lineage Tracking",
    "6. Statistics & Profiling",
    "7. Governance",
    "8. Configuration",
    "9. History & Audit Trail",
    "10. API Reference",
]
for item in toc_items:
    doc.add_paragraph(item)

doc.add_page_break()

# ============================================================================
# Section 1: Introduction
# ============================================================================
doc.add_heading('1. Introduction', level=1)

doc.add_paragraph(
    "This tutorial provides a comprehensive guide to using the DataHub Metadata "
    "Management SDK for managing data assets in a hedge fund environment. "
    "The SDK enables developers to programmatically register datasets, track lineage, "
    "enforce data quality rules, and maintain governance metadata."
)

doc.add_heading('Key Features', level=2)
features = [
    "Automated dataset registration with schema inference",
    "BCBS 239 compliant data quality framework",
    "Column-level data quality assertions with detailed metrics",
    "Data lineage tracking with transformation descriptions",
    "Profile statistics for the Stats tab",
    "CSV-based configuration for static metadata",
    "Comprehensive audit logging",
]
for feature in features:
    doc.add_paragraph(f"• {feature}")

doc.add_heading('Architecture Overview', level=2)
doc.add_paragraph(
    "The SDK consists of the following components:\n\n"
    "• DataHubClient - Main interface for interacting with DataHub\n"
    "• DataQualityChecker - BCBS 239 compliant DQ rules engine\n"
    "• DatasetProfiler - Generates statistics for the Stats tab\n"
    "• ConfigLoader - Loads static configuration from CSV files\n"
    "• AuditLogger - Tracks all metadata operations"
)

# Add home screenshot if available
if screenshots.get("home"):
    doc.add_paragraph()
    doc.add_picture(screenshots["home"]["path"], width=Inches(6))
    caption = doc.add_paragraph("Figure 1: DataHub Home Page")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.runs[0].font.italic = True
    caption.runs[0].font.size = Pt(10)

doc.add_page_break()

# ============================================================================
# Section 2: Getting Started
# ============================================================================
doc.add_heading('2. Getting Started', level=1)

doc.add_heading('Installation', level=2)
doc.add_paragraph("The SDK is installed as part of the project:")

code = doc.add_paragraph()
code.add_run("pip install acryl-datahub pandas numpy faker")
code.runs[0].font.name = 'Consolas'
code.runs[0].font.size = Pt(10)

doc.add_heading('Basic Usage', level=2)
doc.add_paragraph(
    "The simplest way to use the SDK is to import the DataHubClient "
    "and register a dataset:"
)

code_block = """
from datahub_sdk import DataHubClient
import pandas as pd

# Initialize client
client = DataHubClient()

# Load and register a dataset
df = pd.read_csv("trades.csv")
client.register_dataset(
    name="trades.csv",
    df=df,
    description="Trade transactions",
)
"""
code_para = doc.add_paragraph()
code_para.add_run(code_block.strip())
code_para.runs[0].font.name = 'Consolas'
code_para.runs[0].font.size = Pt(9)

doc.add_page_break()

# ============================================================================
# Section 3: Dataset Registration
# ============================================================================
doc.add_heading('3. Dataset Registration', level=1)

doc.add_paragraph(
    "Dataset registration automatically infers schema from a pandas DataFrame "
    "and emits metadata to DataHub. The SDK supports rich metadata including "
    "descriptions, tags, ownership, and custom properties."
)

doc.add_heading('Comprehensive Registration', level=2)
code_block = """
from datahub_sdk import DataHubClient

client = DataHubClient()

# Full registration with all metadata
client.emit_metadata(
    dataset="trades.csv",
    df=df,
    description="Trade execution records",
    tags=["trading", "bcbs239-critical"],
    domain="trading",
    emit_profile=True,
    run_dq_checks=True,
    use_config=True,
)
"""
code_para = doc.add_paragraph()
code_para.add_run(code_block.strip())
code_para.runs[0].font.name = 'Consolas'
code_para.runs[0].font.size = Pt(9)

# Add schema screenshot
if screenshots.get("trades_schema"):
    doc.add_paragraph()
    doc.add_picture(screenshots["trades_schema"]["path"], width=Inches(6))
    caption = doc.add_paragraph("Figure 2: Dataset Schema View")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.runs[0].font.italic = True
    caption.runs[0].font.size = Pt(10)

doc.add_page_break()

# ============================================================================
# Section 4: Data Quality (BCBS 239)
# ============================================================================
doc.add_heading('4. Data Quality (BCBS 239)', level=1)

doc.add_paragraph(
    "The SDK includes a comprehensive BCBS 239 compliant data quality framework. "
    "This framework supports the following quality dimensions:"
)

dimensions = [
    ("Completeness", "Ensures all required data fields are populated"),
    ("Uniqueness", "Validates that key columns contain unique values"),
    ("Validity", "Checks that data conforms to expected formats and ranges"),
    ("Accuracy", "Detects outliers and anomalies in numeric data"),
    ("Timeliness", "Validates date fields are within acceptable ranges"),
    ("Conformity", "Checks data against reference formats (ISIN, LEI, etc.)"),
]

table = doc.add_table(rows=1, cols=2)
table.style = 'Table Grid'
hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Dimension'
hdr_cells[1].text = 'Description'
for dim, desc in dimensions:
    row_cells = table.add_row().cells
    row_cells[0].text = dim
    row_cells[1].text = desc

doc.add_heading('Column-Level Assertions', level=2)
doc.add_paragraph(
    "Each data quality rule generates a detailed assertion with:"
)
assertions_details = [
    "Rule ID (e.g., trades_csv_not_null_trade_id)",
    "BCBS 239 Dimension (completeness, uniqueness, validity, accuracy)",
    "Column name being validated",
    "Total rows evaluated",
    "Passed/Failed row counts",
    "Score percentage",
    "Sample of failed values",
]
for item in assertions_details:
    doc.add_paragraph(f"• {item}")

# Add quality screenshot
if screenshots.get("trades_quality"):
    doc.add_paragraph()
    doc.add_picture(screenshots["trades_quality"]["path"], width=Inches(6))
    caption = doc.add_paragraph("Figure 3: Data Quality Assertions")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.runs[0].font.italic = True
    caption.runs[0].font.size = Pt(10)

doc.add_heading('Example Assertion Results', level=2)
assertion_table = doc.add_table(rows=1, cols=5)
assertion_table.style = 'Table Grid'
hdr = assertion_table.rows[0].cells
hdr[0].text = 'Rule'
hdr[1].text = 'Column'
hdr[2].text = 'Passed'
hdr[3].text = 'Failed'
hdr[4].text = 'Score'

examples = [
    ("not_null_trade_id", "trade_id", "200", "0", "100%"),
    ("unique_trade_id", "trade_id", "200", "0", "100%"),
    ("unique_security_id", "security_id", "50", "150", "25%"),
    ("date_valid_trade_date", "trade_date", "200", "0", "100%"),
]
for rule, col, passed, failed, score in examples:
    row = assertion_table.add_row().cells
    row[0].text = rule
    row[1].text = col
    row[2].text = passed
    row[3].text = failed
    row[4].text = score

# Add DQ Dashboard screenshot
dq_dashboard_path = Path("./docs/screenshots/dq_dashboard.png")
if dq_dashboard_path.exists():
    doc.add_paragraph()
    doc.add_paragraph(
        "The SDK can generate a comprehensive Data Quality Dashboard showing all "
        "column-level assertions with detailed metrics:"
    )
    doc.add_picture(str(dq_dashboard_path), width=Inches(6))
    caption = doc.add_paragraph("Figure 4: Data Quality Dashboard with Column-Level Details")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.runs[0].font.italic = True
    caption.runs[0].font.size = Pt(10)

doc.add_page_break()

# ============================================================================
# Section 5: Lineage Tracking
# ============================================================================
doc.add_heading('5. Lineage Tracking', level=1)

doc.add_paragraph(
    "Data lineage tracks the flow of data from source to derived datasets. "
    "The SDK automatically creates lineage relationships when you specify sources."
)

code_block = """
# Register derived dataset with lineage
client.emit_metadata(
    dataset="enriched_positions.csv",
    df=enriched_df,
    sources=["positions.csv", "securities.csv", "market_data.csv"],
    transformation="JOIN + P&L calculation",
)
"""
code_para = doc.add_paragraph()
code_para.add_run(code_block.strip())
code_para.runs[0].font.name = 'Consolas'
code_para.runs[0].font.size = Pt(9)

# Add lineage screenshot
if screenshots.get("enriched_lineage"):
    doc.add_paragraph()
    doc.add_picture(screenshots["enriched_lineage"]["path"], width=Inches(6))
    caption = doc.add_paragraph("Figure 4: Data Lineage View")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.runs[0].font.italic = True
    caption.runs[0].font.size = Pt(10)

doc.add_page_break()

# ============================================================================
# Section 6: Statistics & Profiling
# ============================================================================
doc.add_heading('6. Statistics & Profiling', level=1)

doc.add_paragraph(
    "The SDK generates comprehensive dataset profiles that populate DataHub's "
    "Stats tab. This includes row counts, column statistics, null percentages, "
    "and value distributions."
)

doc.add_heading('Profile Statistics', level=2)
stats_list = [
    "Row count and column count",
    "Size in bytes",
    "Per-column null counts and percentages",
    "Unique value counts and percentages",
    "Min, max, mean, median, std dev for numeric columns",
    "Quantiles (25th, 50th, 75th, 90th, 95th, 99th)",
    "Top values with frequencies",
    "String length statistics",
]
for stat in stats_list:
    doc.add_paragraph(f"• {stat}")

# Add stats screenshot
if screenshots.get("trades_stats"):
    doc.add_paragraph()
    doc.add_picture(screenshots["trades_stats"]["path"], width=Inches(6))
    caption = doc.add_paragraph("Figure 5: Dataset Statistics")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.runs[0].font.italic = True
    caption.runs[0].font.size = Pt(10)

doc.add_page_break()

# ============================================================================
# Section 7: Governance
# ============================================================================
doc.add_heading('7. Governance', level=1)

doc.add_paragraph(
    "Governance metadata includes domain assignments, tags, and ownership. "
    "These can be configured via CSV files or set programmatically."
)

doc.add_heading('Domains', level=2)
doc.add_paragraph("Datasets can be organized into business domains:")
domains = [
    ("investment", "Portfolio positions and holdings"),
    ("trading", "Trade execution and order management"),
    ("risk", "Risk analytics and exposure"),
    ("market_data", "Securities and market data"),
    ("operations", "Settlement and reconciliation"),
    ("compliance", "Regulatory reporting"),
]
domain_table = doc.add_table(rows=1, cols=2)
domain_table.style = 'Table Grid'
hdr = domain_table.rows[0].cells
hdr[0].text = 'Domain'
hdr[1].text = 'Description'
for domain, desc in domains:
    row = domain_table.add_row().cells
    row[0].text = domain
    row[1].text = desc

doc.add_heading('Tags', level=2)
doc.add_paragraph("Tags provide flexible classification:")
tag_categories = [
    ("data_classification", "pii, confidential, public"),
    ("data_layer", "raw, validated, derived, reporting"),
    ("regulatory", "bcbs239-critical, mifid2"),
    ("timing", "eod, intraday, realtime"),
]
for category, examples in tag_categories:
    doc.add_paragraph(f"• {category}: {examples}")

# Add governance screenshot
if screenshots.get("trades_governance"):
    doc.add_paragraph()
    doc.add_picture(screenshots["trades_governance"]["path"], width=Inches(6))
    caption = doc.add_paragraph("Figure 6: Governance View")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.runs[0].font.italic = True
    caption.runs[0].font.size = Pt(10)

doc.add_page_break()

# ============================================================================
# Section 8: Configuration
# ============================================================================
doc.add_heading('8. Configuration', level=1)

doc.add_paragraph(
    "Static metadata configuration is maintained in CSV files in the ./config directory. "
    "This allows non-developers to manage metadata definitions."
)

doc.add_heading('Configuration Files', level=2)
config_files = [
    ("domains.csv", "Business domain definitions"),
    ("glossary_terms.csv", "Business glossary terms"),
    ("tags.csv", "Tag definitions with categories"),
    ("ownership_mapping.csv", "Dataset-to-owner mappings"),
    ("datasets.csv", "Dataset configurations (domain, tags, SLA)"),
    ("data_quality_rules.csv", "DQ rule definitions"),
]
config_table = doc.add_table(rows=1, cols=2)
config_table.style = 'Table Grid'
hdr = config_table.rows[0].cells
hdr[0].text = 'File'
hdr[1].text = 'Purpose'
for file, purpose in config_files:
    row = config_table.add_row().cells
    row[0].text = file
    row[1].text = purpose

doc.add_heading('Example: datasets.csv', level=2)
csv_example = """dataset_name,domain,tags,source_system,refresh_frequency,sla_time,criticality
trades.csv,trading,"raw,bcbs239-critical",OMS,daily,06:00,high
positions.csv,investment,"book-of-record,raw,bcbs239-critical",PMS,daily,07:00,critical
"""
code_para = doc.add_paragraph()
code_para.add_run(csv_example.strip())
code_para.runs[0].font.name = 'Consolas'
code_para.runs[0].font.size = Pt(9)

doc.add_page_break()

# ============================================================================
# Section 9: History & Audit Trail
# ============================================================================
doc.add_heading('9. History & Audit Trail', level=1)

doc.add_paragraph(
    "DataHub maintains a comprehensive history of all metadata changes, pipeline runs, "
    "and data quality assessment results. This audit trail is essential for regulatory "
    "compliance and troubleshooting."
)

doc.add_heading('Pipeline Runs', level=2)
doc.add_paragraph(
    "Each pipeline execution is tracked with start/end times, status, and affected datasets. "
    "The SDK automatically creates run events when using start_run() and end_run() methods."
)

code_block = """
from datahub_sdk import DataHubClient

client = DataHubClient()
run = client.start_run("daily_etl_pipeline")

# Process datasets...
client.emit_metadata(dataset="trades.csv", df=df)

client.end_run()  # Records completion time and status
"""
code_para = doc.add_paragraph()
code_para.add_run(code_block.strip())
code_para.runs[0].font.name = 'Consolas'
code_para.runs[0].font.size = Pt(9)

# Add runs screenshot
if screenshots.get("trades_runs"):
    doc.add_paragraph()
    doc.add_picture(screenshots["trades_runs"]["path"], width=Inches(6))
    caption = doc.add_paragraph("Figure 7: Dataset Run History")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.runs[0].font.italic = True
    caption.runs[0].font.size = Pt(10)

doc.add_heading('Audit Logging', level=2)
doc.add_paragraph(
    "The SDK maintains local audit logs for all metadata operations in the ./logs directory. "
    "Each log entry includes:"
)
audit_details = [
    "Timestamp (ISO format)",
    "Operation type (register_dataset, emit_lineage, emit_assertion, etc.)",
    "Dataset name",
    "User who performed the action",
    "Status (SUCCESS/FAILURE)",
    "Additional details (row counts, DQ scores, etc.)",
]
for detail in audit_details:
    doc.add_paragraph(f"• {detail}")

doc.add_heading('Ingestion History', level=2)
doc.add_paragraph(
    "DataHub's Ingestion page shows all metadata ingestion runs, including those "
    "from the SDK and other sources."
)

# Add ingestion screenshot
if screenshots.get("ingestion_runs"):
    doc.add_paragraph()
    doc.add_picture(screenshots["ingestion_runs"]["path"], width=Inches(6))
    caption = doc.add_paragraph("Figure 8: Ingestion Run History")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.runs[0].font.italic = True
    caption.runs[0].font.size = Pt(10)

doc.add_page_break()

# ============================================================================
# Section 10: API Reference
# ============================================================================
doc.add_heading('10. API Reference', level=1)

doc.add_heading('DataHubClient', level=2)
methods = [
    ("register_dataset(name, df, ...)", "Register a dataset with schema"),
    ("emit_metadata(dataset, df, ...)", "Comprehensive metadata emission"),
    ("emit_lineage(sources, target)", "Create lineage relationships"),
    ("emit_profile(df, dataset)", "Emit profile statistics"),
    ("emit_assertion(...)", "Emit a DQ assertion with metrics"),
    ("run_quality_checks(df, dataset)", "Run BCBS 239 DQ checks"),
    ("apply_tags(dataset, tags)", "Apply tags to a dataset"),
    ("apply_ownership(dataset, owners)", "Apply ownership"),
    ("assign_domain(dataset, domain_id)", "Assign to domain"),
    ("start_run(pipeline_name)", "Start pipeline run tracking"),
    ("end_run()", "End pipeline run tracking"),
]

method_table = doc.add_table(rows=1, cols=2)
method_table.style = 'Table Grid'
hdr = method_table.rows[0].cells
hdr[0].text = 'Method'
hdr[1].text = 'Description'
for method, desc in methods:
    row = method_table.add_row().cells
    row[0].text = method
    row[1].text = desc

doc.add_heading('DataQualityChecker', level=2)
dq_methods = [
    ("check_not_null(df, column)", "Check for null values"),
    ("check_unique(df, column)", "Check for uniqueness"),
    ("check_date_valid(df, column)", "Validate date format"),
    ("check_no_future_dates(df, column)", "Check for future dates"),
    ("check_numeric_range(df, column, min, max)", "Validate numeric range"),
    ("check_statistical_outliers(df, column)", "Detect outliers"),
    ("check_regex(df, column, pattern)", "Validate with regex"),
    ("run_standard_checks(df, dataset)", "Run all standard checks"),
]

dq_table = doc.add_table(rows=1, cols=2)
dq_table.style = 'Table Grid'
hdr = dq_table.rows[0].cells
hdr[0].text = 'Method'
hdr[1].text = 'Description'
for method, desc in dq_methods:
    row = dq_table.add_row().cells
    row[0].text = method
    row[1].text = desc

# ============================================================================
# Save Document
# ============================================================================
output_path = Path("./docs/DataHub_SDK_Tutorial.docx")
output_path.parent.mkdir(parents=True, exist_ok=True)
doc.save(str(output_path))

print(f"\n✓ Tutorial document saved: {output_path.absolute()}")
print(f"  Screenshots saved in: {SCREENSHOTS_DIR.absolute()}")
print("\nDone!")
