"""
Generate Data Quality Dashboard HTML Report.

This creates a styled HTML report showing DQ assertion details
that can be viewed in browser and captured as screenshot.
"""
import requests
import json
from datetime import datetime
from pathlib import Path

# Query all assertions
def get_all_assertions():
    """Get all assertions from DataHub."""
    datasets = ["trades.csv", "positions.csv", "securities.csv"]
    all_assertions = []
    
    for dataset in datasets:
        query = f"""
        {{
          dataset(urn: "urn:li:dataset:(urn:li:dataPlatform:file,{dataset},PROD)") {{
            assertions(start: 0, count: 50) {{
              assertions {{
                urn
                info {{
                  type
                  description
                }}
                runEvents(status: COMPLETE, limit: 1) {{
                  runEvents {{
                    timestampMillis
                    result {{
                      type
                      rowCount
                      actualAggValue
                      nativeResults {{
                        key
                        value
                      }}
                    }}
                  }}
                }}
              }}
            }}
          }}
        }}
        """
        
        try:
            resp = requests.post('http://localhost:8080/api/graphql', json={'query': query})
            data = resp.json()
            assertions = data.get('data', {}).get('dataset', {}).get('assertions', {}).get('assertions', [])
            
            for a in assertions:
                urn = a.get('urn', '')
                name = urn.split(':')[-1] if urn else 'unknown'
                desc = a.get('info', {}).get('description') or ''
                
                run_events = a.get('runEvents', {}).get('runEvents', [])
                if run_events:
                    result = run_events[0].get('result', {})
                    status = result.get('type', 'UNKNOWN')
                    native = result.get('nativeResults') or []
                    native_dict = {item['key']: item['value'] for item in native}
                    
                    # Skip dimension-level assertions for column table
                    if native_dict.get('column'):
                        all_assertions.append({
                            'dataset': dataset,
                            'rule': name,
                            'column': native_dict.get('column', '-'),
                            'dimension': native_dict.get('bcbs239_dimension', '-'),
                            'status': status,
                            'passed': native_dict.get('passed_rows', '-'),
                            'failed': native_dict.get('failed_rows', '-'),
                            'total': native_dict.get('total_rows', '-'),
                            'score': native_dict.get('score', '-'),
                            'threshold': native_dict.get('threshold', '-'),
                        })
        except Exception as e:
            print(f"Error querying {dataset}: {e}")
    
    return all_assertions

# Generate HTML
def generate_html(assertions):
    """Generate styled HTML report."""
    
    # Group by dataset
    datasets = {}
    for a in assertions:
        ds = a['dataset']
        if ds not in datasets:
            datasets[ds] = []
        datasets[ds].append(a)
    
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Data Quality Dashboard - BCBS 239</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f7fa;
        }}
        .header {{
            background: linear-gradient(135deg, #1a237e 0%, #0d47a1 100%);
            color: white;
            padding: 20px 30px;
            border-radius: 8px;
            margin-bottom: 20px;
        }}
        h1 {{
            margin: 0 0 5px 0;
            font-size: 24px;
        }}
        .subtitle {{
            opacity: 0.9;
            font-size: 14px;
        }}
        .summary {{
            display: flex;
            gap: 20px;
            margin-bottom: 20px;
        }}
        .summary-card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            flex: 1;
            text-align: center;
        }}
        .summary-card h3 {{
            margin: 0 0 10px 0;
            color: #666;
            font-size: 14px;
            text-transform: uppercase;
        }}
        .summary-card .value {{
            font-size: 36px;
            font-weight: bold;
        }}
        .success {{ color: #2e7d32; }}
        .failure {{ color: #c62828; }}
        .neutral {{ color: #1565c0; }}
        
        .dataset-section {{
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-bottom: 20px;
            overflow: hidden;
        }}
        .dataset-header {{
            background: #263238;
            color: white;
            padding: 15px 20px;
            font-size: 16px;
            font-weight: 600;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        th {{
            background: #eceff1;
            padding: 12px 15px;
            text-align: left;
            font-weight: 600;
            color: #37474f;
            font-size: 12px;
            text-transform: uppercase;
            border-bottom: 2px solid #cfd8dc;
        }}
        td {{
            padding: 12px 15px;
            border-bottom: 1px solid #eceff1;
            font-size: 13px;
        }}
        tr:hover {{
            background: #f5f5f5;
        }}
        .status-badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
        }}
        .status-SUCCESS {{
            background: #e8f5e9;
            color: #2e7d32;
        }}
        .status-FAILURE {{
            background: #ffebee;
            color: #c62828;
        }}
        .score-high {{
            color: #2e7d32;
            font-weight: bold;
        }}
        .score-low {{
            color: #c62828;
            font-weight: bold;
        }}
        .dimension-badge {{
            display: inline-block;
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 11px;
            background: #e3f2fd;
            color: #1565c0;
        }}
        .footer {{
            text-align: center;
            color: #666;
            font-size: 12px;
            margin-top: 20px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📊 Data Quality Dashboard</h1>
        <div class="subtitle">BCBS 239 Compliance Report | Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</div>
    </div>
"""
    
    # Calculate summary stats
    total = len(assertions)
    passed = sum(1 for a in assertions if a['status'] == 'SUCCESS')
    failed = total - passed
    pass_rate = (passed / total * 100) if total > 0 else 0
    
    html += f"""
    <div class="summary">
        <div class="summary-card">
            <h3>Total Rules</h3>
            <div class="value neutral">{total}</div>
        </div>
        <div class="summary-card">
            <h3>Passed</h3>
            <div class="value success">{passed}</div>
        </div>
        <div class="summary-card">
            <h3>Failed</h3>
            <div class="value failure">{failed}</div>
        </div>
        <div class="summary-card">
            <h3>Pass Rate</h3>
            <div class="value {'success' if pass_rate >= 95 else 'failure'}">{pass_rate:.1f}%</div>
        </div>
    </div>
"""
    
    # Table per dataset
    for ds_name, ds_assertions in datasets.items():
        html += f"""
    <div class="dataset-section">
        <div class="dataset-header">📁 {ds_name}</div>
        <table>
            <thead>
                <tr>
                    <th>Rule</th>
                    <th>Column</th>
                    <th>Dimension</th>
                    <th>Status</th>
                    <th>Passed</th>
                    <th>Failed</th>
                    <th>Total</th>
                    <th>Score</th>
                </tr>
            </thead>
            <tbody>
"""
        for a in ds_assertions:
            # Format rule name
            rule_name = a['rule'].replace(f"{ds_name.replace('.csv', '')}_csv_", "").replace("_", " ").title()
            
            # Score class
            try:
                score_val = float(a['score'].replace('%', ''))
                score_class = 'score-high' if score_val >= 95 else 'score-low'
            except:
                score_class = ''
            
            html += f"""
                <tr>
                    <td>{rule_name}</td>
                    <td><code>{a['column']}</code></td>
                    <td><span class="dimension-badge">{a['dimension']}</span></td>
                    <td><span class="status-badge status-{a['status']}">{a['status']}</span></td>
                    <td class="success">{a['passed']}</td>
                    <td class="failure">{a['failed']}</td>
                    <td>{a['total']}</td>
                    <td class="{score_class}">{a['score']}</td>
                </tr>
"""
        html += """
            </tbody>
        </table>
    </div>
"""
    
    html += """
    <div class="footer">
        DataHub Metadata Management SDK | BCBS 239 Data Quality Framework
    </div>
</body>
</html>
"""
    return html

# Main
if __name__ == "__main__":
    print("Generating Data Quality Dashboard...")
    
    # Get assertions
    assertions = get_all_assertions()
    print(f"Found {len(assertions)} column-level assertions")
    
    # Generate HTML
    html = generate_html(assertions)
    
    # Save HTML
    output_path = Path("./docs/dq_dashboard.html")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding='utf-8')
    print(f"Saved: {output_path.absolute()}")
    
    # Capture screenshot with Playwright
    print("Capturing screenshot...")
    from playwright.sync_api import sync_playwright
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 1200})
        page.goto(f"file:///{output_path.absolute()}")
        page.screenshot(path="./docs/screenshots/dq_dashboard.png", full_page=True)
        browser.close()
    
    print("Screenshot saved: docs/screenshots/dq_dashboard.png")
    print("Done!")
