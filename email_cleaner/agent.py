"""
Main email cleanup agent orchestrator.

Coordinates ingestion, classification, decision-making, and execution.
"""

from typing import List, Optional
from datetime import datetime, timedelta

from .models import Email, ActionType, DecisionResult
from .audit.logger import AuditLogger
from .classifiers.engine import DeterministicRuleClassifier, HeuristicScoreClassifier
from .decision.engine import DecisionEngine
from .providers.base import EmailProvider


class EmailCleanupAgent:
    """Main orchestrator for email cleanup operations."""
    
    def __init__(
        self,
        provider: EmailProvider,
        dry_run: bool = True,
        log_dir: str = "logs",
        rule_config_path: Optional[str] = None,
    ):
        """Initialize email cleanup agent.
        
        Args:
            provider: Email provider implementation
            dry_run: If True, don't actually delete emails
            log_dir: Directory for logs and audit trail
            rule_config_path: Path to custom rule configuration
        """
        self.provider = provider
        self.dry_run = dry_run
        self.decision_engine = DecisionEngine(rule_config_path)
        self.audit_logger = AuditLogger(log_dir)
        self.logger = self.audit_logger.logger
        
        if dry_run:
            self.logger.info("=== DRY RUN MODE ENABLED ===")
    
    def cleanup(
        self,
        batch_size: int = 500,
        max_emails: Optional[int] = None,
        after_days: int = 0,
    ) -> dict:
        """Execute email cleanup operation.
        
        Args:
            batch_size: Process emails in batches of this size
            max_emails: Maximum total emails to process
            after_days: Only process emails older than this many days
            
        Returns:
            dict: Summary statistics and results
        """
        self.logger.info(f"Starting cleanup (dry_run={self.dry_run})")
        
        # Calculate date range
        if after_days > 0:
            before_date = datetime.now() - timedelta(days=after_days)
        else:
            before_date = None
        
        results = {
            "total_processed": 0,
            "to_keep": [],
            "to_archive": [],
            "to_delete": [],
            "protected": [],
            "errors": [],
        }
        
        processed_count = 0
        batch_num = 0
        
        while True:
            batch_num += 1
            
            # Fetch batch of emails
            self.logger.info(f"Fetching batch {batch_num} (max {batch_size} emails)")
            emails = self.provider.get_emails(
                max_results=batch_size,
                before=before_date,
            )
            
            if not emails:
                self.logger.info("No more emails to process")
                break
            
            # Decide on each email
            for email in emails:
                decision = self.decision_engine.decide(email)
                
                # Record decision
                self.audit_logger.log_action(
                    email_id=email.id,
                    subject=email.subject,
                    sender=email.sender,
                    action=decision.action,
                    confidence=decision.confidence_level,
                    reasons=decision.reasons,
                )
                
                # Categorize
                if decision.action == ActionType.KEEP:
                    results["to_keep"].append(email.id)
                elif decision.action == ActionType.ARCHIVE:
                    results["to_archive"].append(email.id)
                elif decision.action == ActionType.DELETE:
                    results["to_delete"].append(email.id)
                
                processed_count += 1
                results["total_processed"] += 1
                
                if max_emails and processed_count >= max_emails:
                    break
            
            # Execute actions if not dry run
            if not self.dry_run:
                self._execute_actions(results)
            
            if max_emails and processed_count >= max_emails:
                break
        
        # Save audit trail
        self.audit_logger.save_manifest()
        self.audit_logger.save_stats()
        
        return results
    
    def _execute_actions(self, results: dict) -> None:
        """Execute email actions.
        
        Args:
            results: Dictionary with action lists
        """
        # Execute deletions (to trash)
        if results["to_delete"]:
            self.logger.info(f"Moving {len(results['to_delete'])} emails to trash")
            moved, failed = self.provider.move_to_trash(results["to_delete"])
            if failed:
                self.logger.warning(f"Failed to move {len(failed)} emails: {failed}")
                results["errors"].extend(failed)
        
        # Execute archives
        if results["to_archive"]:
            self.logger.info(f"Archiving {len(results['to_archive'])} emails")
            archived, failed = self.provider.archive(results["to_archive"])
            if failed:
                self.logger.warning(f"Failed to archive {len(failed)} emails: {failed}")
                results["errors"].extend(failed)
    
    def restore_emails(self, days_back: int = 7) -> dict:
        """Restore recently deleted emails.
        
        Args:
            days_back: Restore emails deleted in the last N days
            
        Returns:
            dict: Restoration results
        """
        self.logger.info(f"Restoring emails deleted in last {days_back} days")
        
        # Load deletion manifest
        manifest = self.audit_logger.load_manifest()
        
        # Find recent deletions
        cutoff_date = datetime.now() - timedelta(days=days_back)
        to_restore = []
        
        for entry in manifest:
            timestamp = datetime.fromisoformat(entry["timestamp"])
            if timestamp >= cutoff_date:
                to_restore.append(entry["email_id"])
        
        self.logger.info(f"Found {len(to_restore)} emails to restore")
        
        # Restore
        if not self.dry_run and to_restore:
            restored, failed = self.provider.restore_from_trash(to_restore)
            return {
                "restored": restored,
                "failed": failed,
                "total": len(to_restore),
            }
        
        return {
            "restored": 0,
            "failed": [],
            "total": len(to_restore),
            "dry_run": self.dry_run,
        }
    
    def print_summary(self):
        """Print cleanup summary."""
        self.audit_logger.print_summary()
