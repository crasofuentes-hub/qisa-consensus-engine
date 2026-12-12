"""Use recorded estimates for the fraction of delayed shipments. No network access."""

from qisa.agents import collect_case
from qisa.reports import verify_document

if __name__ == "__main__":
    report = collect_case(
        title="Late shipments",
        unit="percent",
        initial=5,
        providers={
            "Depot A": lambda prompt: '{"value": 8, "confidence": 0.65}',
            "Depot B": lambda prompt: '{"value": 6, "confidence": 0.78}',
        },
    )
    print(report["result"])
    print(verify_document(report))
