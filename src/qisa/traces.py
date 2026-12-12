"""Stable step hashes, strict trace decoding and independent content checks."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import asdict, fields, is_dataclass
from typing import Any

from .types import StepRecord, Trace


def _to_jsonable(obj: Any) -> Any:
    if is_dataclass(obj) and not isinstance(obj, type):
        return _to_jsonable(asdict(obj))
    if isinstance(obj, Mapping):
        data = {}
        for key, value in obj.items():
            name = str(key)
            if name in data:
                raise ValueError("Duplicate key after JSON conversion")
            data[name] = _to_jsonable(value)
        return data
    if isinstance(obj, (list, tuple)):
        return [_to_jsonable(x) for x in obj]
    if isinstance(obj, set):
        return sorted([_to_jsonable(x) for x in obj], key=lambda x: json.dumps(x, sort_keys=True))
    return obj


def canonical_json_bytes(payload: Any) -> bytes:
    return json.dumps(
        _to_jsonable(payload),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def strict_loads(data: str | bytes) -> Any:
    """Reject ambiguous keys, non-finite numbers, and invalid Unicode."""

    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = dict(pairs)
        if len(pairs) != len(result):
            raise ValueError("Duplicate JSON key")
        return result

    if isinstance(data, bytes):
        data = data.decode("utf-8-sig")
    result = json.loads(data, object_pairs_hook=unique)
    canonical_json_bytes(result)
    return result


def sha256_hex(payload: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(payload)).hexdigest()


def zero_hash() -> str:
    return "0" * 64


def hash_step(*, step: int, state_hash: str, decision_hash: str, prev_step_hash: str) -> str:
    return sha256_hex(
        {
            "step": step,
            "state_hash": state_hash,
            "decision_hash": decision_hash,
            "prev_step_hash": prev_step_hash,
        }
    )


def trace_to_json(trace: Trace) -> dict[str, Any]:
    data: dict[str, Any] = _to_jsonable(trace)
    if trace.final_state is None:
        del data["final_state"]
    return data


def _check_hashes(data: Mapping[str, Any], fields_to_check: set[str]) -> None:
    for key in sorted(fields_to_check):
        if not isinstance(data[key], str) or not re.fullmatch("[0-9a-f]{64}", data[key]):
            raise ValueError(f"Invalid SHA-256 field {key}")


def trace_from_json(data: Mapping[str, Any]) -> Trace:
    """Parse without coercion. Call verify_trace to check integrity."""
    required = {f.name for f in fields(Trace)} - {"final_state"}
    if not isinstance(data, Mapping) or set(data) not in (required, required | {"final_state"}):
        raise ValueError("Invalid trace fields")
    if "final_state" in data and not isinstance(data["final_state"], dict):
        raise ValueError("Expected a final state object")
    if not isinstance(data["run_id"], str):
        raise ValueError("Expected a string run_id")
    _check_hashes(data, {"input_hash", "output_hash", "trace_hash"})
    if not isinstance(data["records"], list) or not data["records"]:
        raise ValueError("Expected a nonempty list of records")
    keys = {f.name for f in fields(StepRecord)}
    records = []
    for index, row in enumerate(data["records"]):
        if not isinstance(row, dict) or set(row) != keys:
            raise ValueError("Invalid step fields")
        if type(row["step"]) is not int or row["step"] != index:
            raise ValueError(f"Expected consecutive integer step {index}")
        if not isinstance(row["state"], dict) or not isinstance(row["decision"], dict):
            raise ValueError(f"Expected state and decision objects at step {index}")
        _check_hashes(row, {"state_hash", "decision_hash", "step_hash", "prev_step_hash"})
        records.append(StepRecord(**row))
    return Trace(**{**data, "records": tuple(records)})


def verify_trace(trace: Trace) -> bool:
    """Verify internal consistency. An external digest is needed to establish identity."""
    if not isinstance(trace, Trace) or not isinstance(trace.run_id, str):
        return False
    if not isinstance(trace.records, (list, tuple)) or not trace.records:
        return False
    prev = zero_hash()
    try:
        for index, row in enumerate(trace.records):
            if not isinstance(row, StepRecord) or type(row.step) is not int or row.step != index:
                return False
            if not isinstance(row.state, Mapping) or not isinstance(row.decision, Mapping):
                return False
            if row.state_hash != sha256_hex(row.state) or row.decision_hash != sha256_hex(
                row.decision
            ):
                return False
            expected = hash_step(
                step=index,
                state_hash=row.state_hash,
                decision_hash=row.decision_hash,
                prev_step_hash=prev,
            )
            if row.prev_step_hash != prev or row.step_hash != expected:
                return False
            prev = expected
        if trace.input_hash != trace.records[0].state_hash or trace.trace_hash != prev:
            return False
        # Legacy records capture pre-step states. A stable last step supplies the output.
        # A changing last step must carry its post-step state for independent checking.
        if trace.final_state is None:
            return trace.output_hash == trace.records[-1].state_hash
        return (
            isinstance(trace.final_state, Mapping)
            and trace.output_hash != trace.records[-1].state_hash
            and trace.output_hash == sha256_hex(trace.final_state)
        )
    except (ValueError, TypeError, OverflowError, RecursionError):
        return False
