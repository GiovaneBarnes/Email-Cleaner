"""
Core data models for email cleaner system.

Defines the structure for emails, actions, and audit logs.
"""

from dataclasses import dataclass, field, asdict
from enum import Enum
from datetime import datetime
from typing import List, Optional
import json


class ActionType(Enum):
    """Types of actions that can be performed on emails."""
    KEEP = "KEEP"
    ARCHIVE = "ARCHIVE"
    DELETE = "DELETE"
    RESTORE = "RESTORE"


class ConfidenceLevel(Enum):
    """Confidence levels for classification decisions."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass
class Email:
    """Represents an email message."""
    id: str
    subject: str
    sender: str
    sender_domain: str
    received_at: datetime
    opened: bool = False
    has_attachments: bool = False
    has_unsubscribe: bool = False
    is_starred: bool = False
    labels: List[str] = field(default_factory=list)
    thread_count: int = 1
    content_preview: str = ""
    
    @property
    def age_days(self) -> int:
        """Calculate email age in days."""
        return (datetime.now() - self.received_at).days


@dataclass
class ClassificationResult:
    """Result of email classification."""
    email_id: str
    category: str  # IMPORTANT, PERSONAL, TRANSACTIONAL, PROMOTION, SPAM
    confidence: float  # 0.0 to 1.0
    scores: dict = field(default_factory=dict)
    reasoning: List[str] = field(default_factory=list)


@dataclass
class DecisionResult:
    """Decision engine output for an email."""
    email_id: str
    action: ActionType
    confidence_level: ConfidenceLevel
    reasons: List[str]
    can_restore: bool = True
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "email_id": self.email_id,
            "action": self.action.value,
            "confidence_level": self.confidence_level.value,
            "reasons": self.reasons,
            "can_restore": self.can_restore,
        }


@dataclass
class AuditLog:
    """Audit log entry for email actions."""
    log_id: str
    email_id: str
    subject: str
    sender: str
    action: ActionType
    confidence: ConfidenceLevel
    reasons: List[str]
    timestamp: datetime
    user_id: Optional[str] = None
    reverse_action: Optional[ActionType] = None
    reverse_timestamp: Optional[datetime] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "log_id": self.log_id,
            "email_id": self.email_id,
            "subject": self.subject,
            "sender": self.sender,
            "action": self.action.value,
            "confidence": self.confidence.value,
            "reasons": self.reasons,
            "timestamp": self.timestamp.isoformat(),
            "user_id": self.user_id,
            "reverse_action": self.reverse_action.value if self.reverse_action else None,
            "reverse_timestamp": self.reverse_timestamp.isoformat() if self.reverse_timestamp else None,
        }


@dataclass
class CleanupStats:
    """Statistics for cleanup operations."""
    total_scanned: int = 0
    total_kept: int = 0
    total_archived: int = 0
    total_deleted: int = 0
    total_restored: int = 0
    false_positives: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "total_scanned": self.total_scanned,
            "total_kept": self.total_kept,
            "total_archived": self.total_archived,
            "total_deleted": self.total_deleted,
            "total_restored": self.total_restored,
            "false_positives": self.false_positives,
            "timestamp": self.timestamp.isoformat(),
        }
