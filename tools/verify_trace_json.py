"""Compatibility wrapper for the original standalone validator."""

import argparse
from pathlib import Path

from qisa import Trace, trace_from_json, verify_trace
from qisa.cli import read_document


def load_trace_json(path: Path) -> Trace:
    return trace_from_json(read_document(path))


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a QISA trace")
    parser.add_argument("trace_json", type=Path)
    args = parser.parse_args()
    try:
        valid = verify_trace(load_trace_json(args.trace_json))
    except (OSError, ValueError, RecursionError, OverflowError):
        valid = False
    print("VALID" if valid else "INVALID")
    return 0 if valid else 2


if __name__ == "__main__":
    raise SystemExit(main())
