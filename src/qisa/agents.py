"""Opt-in bridge for caller-owned local models, SDK clients or saved answers."""

from collections.abc import Callable, Mapping
from typing import Any

from .reports import _label, _number, run_case
from .traces import strict_loads


def collect_case(
    *, title: str, unit: str, initial: float, providers: Mapping[str, Callable[[str], str]]
) -> dict[str, Any]:
    """Request each answer once. Fail closed on missing or malformed data.

    A provider accepts a prompt and returns a JSON string. The caller controls
    credentials, timeouts, retries and budgets. Replay does not call providers.
    """
    if not 2 <= len(providers) <= 32:
        raise ValueError("Use 2 to 32 providers")
    # Validate local metadata before allowing any potentially billable callback.
    title, unit, initial = _label(title, 100), _label(unit, 18), _number(initial)
    names = [_label(name, 48).casefold() for name in providers]
    if len(set(names)) != len(names) or not all(callable(p) for p in providers.values()):
        raise ValueError("Expected distinct names and callable providers")
    prompt = (
        f"{title} (unit: {unit}, current value: {initial}). "
        'Return a JSON object with a numeric "value" and a "confidence" between 0 and 1.'
    )
    rows = []
    for name, provider in sorted(providers.items()):
        raw = provider(prompt)
        if not isinstance(raw, str) or len(raw) > 4096:
            raise ValueError("Expected a short JSON answer")
        answer = strict_loads(raw)
        if not isinstance(answer, dict) or set(answer) != {"value", "confidence"}:
            raise ValueError("Expected value and confidence")
        rows.append(
            {
                "name": name,
                "value": _number(answer["value"]),
                "confidence": _number(answer["confidence"], 0, 1),
            }
        )
    return run_case({"title": title, "unit": unit, "initial": initial, "proposals": rows})
