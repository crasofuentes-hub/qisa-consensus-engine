"""Public entry points for fixed-point iteration."""

from .engine import FixpointResult, run_fixpoint
from .types import ConsensusConfig

__all__ = ["ConsensusConfig", "FixpointResult", "run_fixpoint"]
