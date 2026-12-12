"""QISA command line. All file inputs are data, never executable operators."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from collections.abc import Iterable
from typing import Any

from . import __version__
from .reports import LIMIT, run_case, verify_document
from .traces import strict_loads


def read_document(path: Path) -> Any:
    if path == Path("-"):
        data = sys.stdin.buffer.read(LIMIT + 1)
    else:
        with path.open("rb") as stream:
            data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("File exceeds 1 MiB")
    return strict_loads(data)


def main(argv: Iterable[str | Path] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="qisa")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd, help_text in (
        ("run", "Evaluate a numeric case"),
        ("verify", "Inspect a trace or replay a report"),
        ("replay", "Reproduce an exported report"),
    ):
        sub = commands.add_parser(cmd, help=help_text)
        sub.add_argument("path", type=Path)
        if cmd != "verify":
            sub.add_argument("-o", "--out", type=Path, help="Create a new JSON file")
        if cmd != "run":
            sub.add_argument("--expect", help="Digest from an independent source")
    serve = commands.add_parser("serve", help="Open the offline workbench on loopback")
    serve.add_argument("--port", type=int, default=0)
    serve.add_argument("--open", action="store_true")
    args = parser.parse_args(None if argv is None else list(map(str, argv)))
    try:
        if args.command == "serve":
            from .server import serve_local

            serve_local(args.port, args.open)
            return 0
        data = read_document(args.path)
        if args.command == "run":
            result = run_case(data)
        else:
            result = verify_document(data, args.expect)
            if args.command == "replay":
                if not result["replayed"]:
                    raise ValueError("Replay needs a full report with inputs")
                result = run_case(data["case"])
        output = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if getattr(args, "out", None):
            with args.out.open("x", encoding="utf-8", newline="\n") as fp:
                fp.write(output)
        else:
            sys.stdout.write(output)
        return 0
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        print(f"QISA: {exc}", file=sys.stderr)
        return 2
