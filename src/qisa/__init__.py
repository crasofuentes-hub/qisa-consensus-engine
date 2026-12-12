from __future__ import annotations

from .aggregation import Outcome, aggregate
from .quality import trajectory_metrics
from .engine import FixpointResult, run_fixpoint
from .operators import make_perspective_operator, make_policy_operator
from .perspectives import Opinion, Perspective
from .traces import trace_from_json, trace_to_json, verify_trace
from .types import ConsensusConfig, StepRecord, Trace
from .errors import NonConvergentError


__all__ = [
    "__version__",
    "aggregate",
    "Outcome",
    "trajectory_metrics",
    "ConsensusConfig",
    "FixpointResult",
    "make_perspective_operator",
    "make_policy_operator",
    "NonConvergentError",
    "Opinion",
    "Perspective",
    "run_fixpoint",
    "StepRecord",
    "Trace",
    "trace_from_json",
    "trace_to_json",
    "verify_trace",
]
__version__ = "0.3.0"
