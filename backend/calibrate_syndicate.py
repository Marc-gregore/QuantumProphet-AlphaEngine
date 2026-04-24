import re
import os
import json
from strategy_engine import strategy_engine

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_PATH = os.path.join(BASE_DIR, "syndicate_backtest_report.md")

def parse_report(report_content):
    """
    Parses the Markdown table from the report.
    Expected format: | Ligue ID | Paris | Win Rate | Profit | ROI |
    """
    leagues = []
    # Match rows like: | 39 | 2481 | 32.6% | +56009.0€ | **+22.6%** |
    pattern = r"\|\s*(\d+)\s*\|\s*\d+\s*\|\s*([\d.]+)%\s*\|\s*[\+\-]?[\d.]+€\s*\|\s*\*\*?([\+\-]?[\d.]+)%\*\*?\s*\|"
    
    matches = re.finditer(pattern, report_content)
    for m in matches:
        leagues.append({
            "name": m.group(1), # We use League ID as name for exact correlation
            "win_rate": float(m.group(2)),
            "roi": float(m.group(3))
        })
    return leagues

def run_calibration():
    print("🚀 Starting Automatic Syndicate Calibration...")
    
    if not os.path.exists(REPORT_PATH):
        print(f"❌ Report not found at {REPORT_PATH}")
        return

    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    leagues_data = parse_report(content)
    
    if not leagues_data:
        print("⚠️ No league performance data found in report.")
        return

    print(f"📊 Found data for {len(leagues_data)} leagues.")
    for l in leagues_data:
        print(f"  - Ligue {l['name']}: ROI {l['roi']}% (Win Rate {l['win_rate']}%)")

    # Update the engine
    strategy_engine.update_from_backtest(leagues_data)
    print("✅ Strategy calibration successfully updated.")

if __name__ == "__main__":
    run_calibration()

