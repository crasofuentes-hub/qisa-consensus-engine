"""Run and replay the delivery example from any working directory."""

import json
from pathlib import Path
from qisa.reports import run_case, verify_document

if __name__ == "__main__":
    case = json.loads(Path(__file__).with_name("delivery.json").read_text(encoding="utf-8"))
    report = run_case(case)
    print(json.dumps(report["result"], indent=2))
    print(verify_document(report))
