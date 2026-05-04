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

# Optional providers (may not be installed)
try:
    from .providers.gmail import GmailProvider
except ImportError:
    GmailProvider = None

try:
    from .providers.outlook import OutlookProvider
except ImportError:
    OutlookProvider = None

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
    "GmailProvider",
    "OutlookProvider",
]
