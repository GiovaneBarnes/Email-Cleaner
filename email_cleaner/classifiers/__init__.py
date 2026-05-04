"""Email classification engines."""

from .engine import (
    DeterministicRuleClassifier,
    HeuristicScoreClassifier,
    ProtectionListChecker,
)

__all__ = [
    "DeterministicRuleClassifier",
    "HeuristicScoreClassifier",
    "ProtectionListChecker",
]
