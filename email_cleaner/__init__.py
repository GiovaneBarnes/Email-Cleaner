"""Email Cleaner - Safe, scalable email cleanup agent."""

from .models import (
    Email,
    ActionType,
    ConfidenceLevel,
    ClassificationResult,
    DecisionResult,
    AuditLog,
    CleanupStats,
)
from .agent import EmailCleanupAgent
from .audit.logger import AuditLogger
from .decision.engine import DecisionEngine
from .classifiers.engine import (
    DeterministicRuleClassifier,
    HeuristicScoreClassifier,
    ProtectionListChecker,
)
from .providers.base import EmailProvider, MockEmailProvider

__version__ = "0.1.0"
__all__ = [
    "Email",
    "ActionType",
    "ConfidenceLevel",
    "ClassificationResult",
    "DecisionResult",
    "AuditLog",
    "CleanupStats",
    "EmailCleanupAgent",
    "AuditLogger",
    "DecisionEngine",
    "DeterministicRuleClassifier",
    "HeuristicScoreClassifier",
    "ProtectionListChecker",
    "EmailProvider",
    "MockEmailProvider",
]
