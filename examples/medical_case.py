"""Synthetic scheduling example for conference room allocation. No patient or clinical data."""

from qisa.reports import run_case

if __name__ == "__main__":
    report = run_case(
        {
            "title": "Training room allocation",
            "unit": "chairs",
            "initial": 16,
            "proposals": [
                {"name": "Registration", "value": 18, "confidence": 0.9},
                {"name": "Facilities", "value": 22, "confidence": 0.8},
            ],
        }
    )
    print(report["result"])
