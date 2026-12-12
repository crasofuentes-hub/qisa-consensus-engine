"""Bounded profiles for fixed, externally supplied values."""

from typing import Any, Literal, Mapping, cast
from .aggregation import number
from .perspectives import Opinion, Perspective

Domain = Literal["numeric", "risk", "scoring", "medical_capacity"]
LIMITS = {"numeric": (-1e9, 1e9), "risk": (0, 1), "scoring": (0, 100), "medical_capacity": (0, 1e9)}


def parse_domain(domain: str) -> Domain:
    if domain not in LIMITS:
        raise ValueError("Unknown domain")
    return cast(Domain, domain)


def make_perspective(
    name: str, value: float, confidence: float, *, domain: Domain = "numeric"
) -> Perspective:
    """Return a pure source. Capacity represents an administrative count only."""
    parse_domain(domain)
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 48 or not name.isprintable():
        raise ValueError("Invalid source name")
    name = name.strip()
    value = number(value, *LIMITS[domain])
    if domain == "medical_capacity" and not value.is_integer():
        raise ValueError("Expected a whole number of available slots")
    weight = number(confidence, 0, 1)

    def fixed(state: Mapping[str, Any], step: int) -> Opinion:
        return Opinion(name, {"x_target": value}, weight, domain)

    setattr(fixed, "perspective_id", name)
    return fixed
