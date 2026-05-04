"""
Audit and logging system for email cleanup operations.

Provides immutable logging of all actions for reversibility and compliance.
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import logging

from .models import AuditLog, ActionType, ConfidenceLevel, CleanupStats


class AuditLogger:
    """Immutable audit logger for email cleanup operations."""
    
    def __init__(self, log_dir: str = "logs"):
        """Initialize audit logger.
        
        Args:
            log_dir: Directory to store audit logs
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup Python logging
        self.logger = logging.getLogger("EmailCleaner.Audit")
        handler = logging.FileHandler(self.log_dir / "audit.log")
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)
        
        self.stats = CleanupStats()
        self.audit_logs: List[AuditLog] = []
    
    def log_action(
        self,
        email_id: str,
        subject: str,
        sender: str,
        action: ActionType,
        confidence: ConfidenceLevel,
        reasons: List[str],
        user_id: Optional[str] = None,
    ) -> AuditLog:
        """Log an email action with immutable record.
        
        Args:
            email_id: Unique email identifier
            subject: Email subject
            sender: Sender email address
            action: Action taken (KEEP, ARCHIVE, DELETE, RESTORE)
            confidence: Confidence level of decision
            reasons: List of reasons for action
            user_id: Optional user ID performing action
            
        Returns:
            AuditLog: The created audit log entry
        """
        log_id = str(uuid.uuid4())
        timestamp = datetime.now()
        
        audit_log = AuditLog(
            log_id=log_id,
            email_id=email_id,
            subject=subject,
            sender=sender,
            action=action,
            confidence=confidence,
            reasons=reasons,
            timestamp=timestamp,
            user_id=user_id,
        )
        
        self.audit_logs.append(audit_log)
        
        # Update stats
        if action == ActionType.KEEP:
            self.stats.total_kept += 1
        elif action == ActionType.ARCHIVE:
            self.stats.total_archived += 1
        elif action == ActionType.DELETE:
            self.stats.total_deleted += 1
        elif action == ActionType.RESTORE:
            self.stats.total_restored += 1
        
        self.stats.total_scanned += 1
        
        # Log to file
        self.logger.info(
            f"[{action.value}] {email_id} from {sender}: {', '.join(reasons)}"
        )
        
        return audit_log
    
    def save_manifest(self, filename: str = "deletion_manifest.jsonl") -> Path:
        """Save deletion manifest for recovery purposes.
        
        Args:
            filename: Output filename for manifest
            
        Returns:
            Path: Path to saved manifest file
        """
        manifest_path = self.log_dir / filename
        
        with open(manifest_path, 'w') as f:
            for log in self.audit_logs:
                if log.action == ActionType.DELETE:
                    f.write(json.dumps(log.to_dict()) + '\n')
        
        self.logger.info(f"Manifest saved to {manifest_path}")
        return manifest_path
    
    def load_manifest(self, filename: str = "deletion_manifest.jsonl") -> List[dict]:
        """Load deletion manifest for recovery.
        
        Args:
            filename: Manifest filename to load
            
        Returns:
            List[dict]: List of deletion records
        """
        manifest_path = self.log_dir / filename
        
        if not manifest_path.exists():
            self.logger.warning(f"Manifest not found: {manifest_path}")
            return []
        
        deletions = []
        with open(manifest_path, 'r') as f:
            for line in f:
                if line.strip():
                    deletions.append(json.loads(line))
        
        return deletions
    
    def save_stats(self, filename: str = "cleanup_stats.json") -> Path:
        """Save cleanup statistics.
        
        Args:
            filename: Output filename for stats
            
        Returns:
            Path: Path to saved stats file
        """
        stats_path = self.log_dir / filename
        
        with open(stats_path, 'w') as f:
            json.dump(self.stats.to_dict(), f, indent=2)
        
        self.logger.info(f"Stats saved to {stats_path}")
        return stats_path
    
    def report_false_positive(self, email_id: str):
        """Report a false positive deletion.
        
        Args:
            email_id: Email that was incorrectly deleted
        """
        self.stats.false_positives += 1
        self.logger.warning(f"False positive reported for {email_id}")
    
    def get_stats(self) -> CleanupStats:
        """Get current cleanup statistics.
        
        Returns:
            CleanupStats: Current statistics
        """
        return self.stats
    
    def print_summary(self):
        """Print human-readable summary of cleanup operations."""
        stats = self.stats
        print("\n" + "=" * 60)
        print("EMAIL CLEANUP SUMMARY")
        print("=" * 60)
        print(f"Total Scanned:       {stats.total_scanned:>10}")
        print(f"Kept:                {stats.total_kept:>10}")
        print(f"Archived:            {stats.total_archived:>10}")
        print(f"Deleted:             {stats.total_deleted:>10}")
        print(f"Restored:            {stats.total_restored:>10}")
        print(f"False Positives:     {stats.false_positives:>10}")
        print("=" * 60 + "\n")
