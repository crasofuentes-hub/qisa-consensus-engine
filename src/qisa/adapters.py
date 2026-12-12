"""Translate recorded responses outside the fixed-point loop. No network calls."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from typing import Any, Mapping

from .profiles import Domain, make_perspective
from .perspectives import Opinion
from .reports import run_case
from .traces import strict_loads


@dataclass(frozen=True, slots=True)
class CapturedOpinion:
    opinion: Opinion
    prompt_sha256: str
    domain: Domain


def capture_response(
    name: str, prompt: str, raw: str, *, domain: Domain = "numeric"
) -> CapturedOpinion:
    if (
        not isinstance(prompt, str)
        or not prompt.strip()
        or not isinstance(raw, str)
        or len(raw) > 4096
    ):
        raise ValueError("Expected a prompt and a short response")
    data = strict_loads(raw)
    if not isinstance(data, dict) or set(data) != {"value", "confidence"}:
        raise ValueError("Expected exactly value and confidence")
    opinion = make_perspective(name, data["value"], data["confidence"], domain=domain)({}, 0)
    return CapturedOpinion(opinion, sha256(prompt.encode("utf8")).hexdigest(), domain)


def evaluate_responses(
    *,
    title: str,
    unit: str,
    initial: float,
    prompt: str,
    responses: Mapping[str, str],
    domain: Domain = "numeric",
    method: str = "confidence",
    min_coherence: float = 0,
) -> dict[str, Any]:
    """Capture one prompt and a named set of answers, then run a replayable decision."""
    if not 2 <= len(responses) <= 32 or method not in ("confidence", "weighted_majority", "median"):
        raise ValueError("Expected 2 to 32 responses and a numeric method")
    captures = [capture_response(k, prompt, v, domain=domain) for k, v in responses.items()]
    proposals = [
        {
            "name": c.opinion.name,
            "value": c.opinion.values["x_target"],
            "confidence": c.opinion.confidence,
        }
        for c in captures
    ]
    return run_case(
        {
            "title": title,
            "unit": unit,
            "initial": initial,
            "proposals": proposals,
            "policy": {
                "method": method,
                "min_coherence": min_coherence,
                "prompt_sha256": captures[0].prompt_sha256,
                "domain": domain,
            },
        }
    )
