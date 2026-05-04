"""
Email provider interfaces and base classes for Gmail, Outlook, etc.

Implements pluggable provider pattern for different email services.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Tuple
from datetime import datetime
from ..models import Email, ActionType


class EmailProvider(ABC):
    """Abstract base class for email providers."""
    
    @abstractmethod
    def authenticate(self, credentials: dict) -> bool:
        """Authenticate with email service.
        
        Args:
            credentials: Provider-specific credentials
            
        Returns:
            bool: True if authentication successful
        """
        pass
    
    @abstractmethod
    def get_emails(
        self,
        max_results: int = 100,
        after: Optional[datetime] = None,
        before: Optional[datetime] = None,
        query: Optional[str] = None,
    ) -> List[Email]:
        """Fetch emails from the service.
        
        Args:
            max_results: Maximum number of emails to fetch
            after: Only get emails after this date
            before: Only get emails before this date
            query: Optional provider-specific search query
            
        Returns:
            List of Email objects
        """
        pass
    
    @abstractmethod
    def move_to_trash(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Move emails to trash.
        
        Args:
            email_ids: List of email IDs to trash
            
        Returns:
            Tuple of (successfully_moved, failed_ids)
        """
        pass
    
    @abstractmethod
    def restore_from_trash(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Restore emails from trash.
        
        Args:
            email_ids: List of email IDs to restore
            
        Returns:
            Tuple of (successfully_restored, failed_ids)
        """
        pass
    
    @abstractmethod
    def permanently_delete(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Permanently delete emails.
        
        Args:
            email_ids: List of email IDs to permanently delete
            
        Returns:
            Tuple of (successfully_deleted, failed_ids)
        """
        pass
    
    @abstractmethod
    def archive(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Archive emails.
        
        Args:
            email_ids: List of email IDs to archive
            
        Returns:
            Tuple of (successfully_archived, failed_ids)
        """
        pass


class MockEmailProvider(EmailProvider):
    """Mock email provider for testing without API access."""
    
    def __init__(self):
        """Initialize mock provider."""
        self.emails: dict = {}
        self.trash: set = set()
        self.archived: set = set()
        self.authenticated = False
    
    def authenticate(self, credentials: dict) -> bool:
        """Mock authentication."""
        self.authenticated = True
        return True
    
    def add_test_email(
        self,
        email_id: str,
        subject: str,
        sender: str,
        sender_domain: str,
        received_at: datetime,
        **kwargs
    ) -> Email:
        """Add a test email to the mock provider.
        
        Args:
            email_id: Unique email ID
            subject: Email subject
            sender: Sender email address
            sender_domain: Sender domain
            received_at: Received timestamp
            **kwargs: Additional Email attributes
            
        Returns:
            Email: Created email object
        """
        email = Email(
            id=email_id,
            subject=subject,
            sender=sender,
            sender_domain=sender_domain,
            received_at=received_at,
            **kwargs
        )
        self.emails[email_id] = email
        return email
    
    def get_emails(
        self,
        max_results: int = 100,
        after: Optional[datetime] = None,
        before: Optional[datetime] = None,
        query: Optional[str] = None,
    ) -> List[Email]:
        """Get all non-trashed, non-archived emails."""
        emails = [
            e for eid, e in self.emails.items()
            if eid not in self.trash and eid not in self.archived
        ]
        
        if after:
            emails = [e for e in emails if e.received_at >= after]
        if before:
            emails = [e for e in emails if e.received_at <= before]
        
        return emails[:max_results]
    
    def move_to_trash(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Move emails to trash."""
        success = 0
        failed = []
        
        for eid in email_ids:
            if eid in self.emails and eid not in self.trash:
                self.trash.add(eid)
                success += 1
            else:
                failed.append(eid)
        
        return success, failed
    
    def restore_from_trash(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Restore emails from trash."""
        success = 0
        failed = []
        
        for eid in email_ids:
            if eid in self.trash:
                self.trash.remove(eid)
                success += 1
            else:
                failed.append(eid)
        
        return success, failed
    
    def permanently_delete(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Permanently delete emails (marked as deleted, not actually removed)."""
        success = 0
        failed = []
        
        for eid in email_ids:
            if eid in self.emails:
                self.emails[eid].labels = list(set(self.emails[eid].labels)) + ["PERMANENTLY_DELETED"]
                success += 1
            else:
                failed.append(eid)
        
        return success, failed
    
    def archive(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Archive emails."""
        success = 0
        failed = []
        
        for eid in email_ids:
            if eid in self.emails and eid not in self.archived:
                self.archived.add(eid)
                success += 1
            else:
                failed.append(eid)
        
        return success, failed
