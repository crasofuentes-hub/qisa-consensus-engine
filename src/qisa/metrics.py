"""Public entry points for numeric and categorical diagnostics."""

from .consensus import coherence_score
from .quality import compute_quality_metrics, disagreement_entropy, numeric_variance

__all__ = ["coherence_score", "compute_quality_metrics", "disagreement_entropy", "numeric_variance"]
