"""
Tests for email cleaner core components.
"""

import pytest
from datetime import datetime, timedelta

from email_cleaner import (
    Email,
    ActionType,
    ConfidenceLevel,
    DecisionEngine,
    DeterministicRuleClassifier,
    HeuristicScoreClassifier,
    ProtectionListChecker,
    MockEmailProvider,
    EmailCleanupAgent,
)


@pytest.fixture
def old_facebook_email():
    """Fixture for old Facebook notification."""
    return Email(
        id="test_fb_001",
        subject="Your friend commented on your post",
        sender="notification@facebookmail.com",
        sender_domain="facebookmail.com",
        received_at=datetime.now() - timedelta(days=180),
    )


@pytest.fixture
def recent_work_email():
    """Fixture for recent work email."""
    return Email(
        id="test_work_001",
        subject="Q2 Financial Report",
        sender="alice@company.com",
        sender_domain="company.com",
        received_at=datetime.now() - timedelta(days=1),
        has_attachments=True,
    )


@pytest.fixture
def old_newsletter():
    """Fixture for old newsletter."""
    return Email(
        id="test_news_001",
        subject="Weekly Digest - Tech News",
        sender="newsletter@techsite.com",
        sender_domain="techsite.com",
        received_at=datetime.now() - timedelta(days=90),
        has_unsubscribe=True,
    )


@pytest.fixture
def starred_email():
    """Fixture for starred email."""
    return Email(
        id="test_starred_001",
        subject="Important Meeting Notes",
        sender="bob@company.com",
        sender_domain="company.com",
        received_at=datetime.now() - timedelta(days=10),
        is_starred=True,
    )


class TestDeterministicClassifier:
    """Test deterministic rule-based classifier."""
    
    def test_facebook_notification_deleted(self, old_facebook_email):
        """Old Facebook notifications should be deleted."""
        classifier = DeterministicRuleClassifier()
        result = classifier.classify(old_facebook_email)
        
        assert result is not None
        assert result.category == ActionType.DELETE.value
        assert result.confidence > 0.9
    
    def test_recent_email_not_matched(self, old_facebook_email):
        """Recent emails shouldn't match old-email rules."""
        recent_fb = Email(
            id="test_fb_recent",
            subject="Your friend commented",
            sender="notification@facebookmail.com",
            sender_domain="facebookmail.com",
            received_at=datetime.now() - timedelta(days=30),
        )
        
        classifier = DeterministicRuleClassifier()
        result = classifier.classify(recent_fb)
        
        assert result is None
    
    def test_newsletter_deleted(self, old_newsletter):
        """Old newsletters should be deleted."""
        classifier = DeterministicRuleClassifier()
        result = classifier.classify(old_newsletter)
        
        assert result is not None
        assert result.category == ActionType.DELETE.value


class TestHeuristicClassifier:
    """Test heuristic scoring classifier."""
    
    def test_high_score_triggers_deletion(self, old_newsletter):
        """High-scoring emails should be marked for deletion."""
        classifier = HeuristicScoreClassifier(threshold=5.0)
        result = classifier.classify(old_newsletter)
        
        assert result is not None
        assert result.category == ActionType.DELETE.value
    
    def test_recent_opened_email_protected(self):
        """Recently opened emails should have negative score."""
        email = Email(
            id="test_opened",
            subject="Some newsletter",
            sender="newsletter@site.com",
            sender_domain="site.com",
            received_at=datetime.now() - timedelta(days=10),
            has_unsubscribe=True,
            opened=True,
        )
        
        classifier = HeuristicScoreClassifier(threshold=5.0)
        result = classifier.classify(email)
        
        # Opened email might not reach deletion threshold
        assert result is None or result.confidence < 0.8


class TestProtectionListChecker:
    """Test protection list checker."""
    
    def test_starred_emails_protected(self, starred_email):
        """Starred emails should be protected."""
        checker = ProtectionListChecker()
        assert checker.should_protect(starred_email) is True
    
    def test_attachment_emails_protected(self, recent_work_email):
        """Emails with attachments should be protected."""
        checker = ProtectionListChecker()
        assert checker.should_protect(recent_work_email) is True
    
    def test_bank_emails_protected(self):
        """Bank emails should be protected."""
        email = Email(
            id="test_bank",
            subject="Your Bank Statement",
            sender="noreply@bank.com",
            sender_domain="bank.com",
            received_at=datetime.now() - timedelta(days=30),
        )
        
        checker = ProtectionListChecker()
        assert checker.should_protect(email) is True
    
    def test_important_label_protected(self):
        """Emails marked as important should be protected."""
        email = Email(
            id="test_important",
            subject="Important Email",
            sender="someone@example.com",
            sender_domain="example.com",
            received_at=datetime.now() - timedelta(days=30),
            labels=["IMPORTANT"],
        )
        
        checker = ProtectionListChecker()
        assert checker.should_protect(email) is True


class TestDecisionEngine:
    """Test decision engine."""
    
    def test_old_facebook_deleted(self, old_facebook_email):
        """Old Facebook emails should be marked for deletion."""
        engine = DecisionEngine()
        decision = engine.decide(old_facebook_email)
        
        assert decision.action == ActionType.DELETE
        assert decision.confidence_level in [
            ConfidenceLevel.HIGH,
            ConfidenceLevel.CRITICAL,
        ]
    
    def test_starred_email_kept(self, starred_email):
        """Starred emails should always be kept."""
        engine = DecisionEngine()
        decision = engine.decide(starred_email)
        
        assert decision.action == ActionType.KEEP
        assert decision.confidence_level == ConfidenceLevel.CRITICAL
    
    def test_work_email_with_attachments_kept(self, recent_work_email):
        """Work emails with attachments should be kept."""
        engine = DecisionEngine()
        decision = engine.decide(recent_work_email)
        
        assert decision.action == ActionType.KEEP


class TestMockProvider:
    """Test mock email provider."""
    
    def test_add_and_retrieve_emails(self):
        """Test adding and retrieving emails."""
        provider = MockEmailProvider()
        provider.authenticate({})
        
        email = provider.add_test_email(
            email_id="test_1",
            subject="Test",
            sender="test@example.com",
            sender_domain="example.com",
            received_at=datetime.now(),
        )
        
        emails = provider.get_emails()
        assert len(emails) == 1
        assert emails[0].id == "test_1"
    
    def test_trash_and_restore(self):
        """Test moving to trash and restoring."""
        provider = MockEmailProvider()
        provider.authenticate({})
        
        provider.add_test_email(
            email_id="test_1",
            subject="Test",
            sender="test@example.com",
            sender_domain="example.com",
            received_at=datetime.now(),
        )
        
        # Move to trash
        moved, failed = provider.move_to_trash(["test_1"])
        assert moved == 1
        assert len(failed) == 0
        
        # Email should not appear in get_emails
        assert len(provider.get_emails()) == 0
        
        # Restore
        restored, failed = provider.restore_from_trash(["test_1"])
        assert restored == 1
        
        # Email should appear again
        assert len(provider.get_emails()) == 1


class TestEmailCleanupAgent:
    """Test email cleanup agent."""
    
    def test_dry_run_no_deletion(self):
        """Dry run should not delete emails."""
        provider = MockEmailProvider()
        provider.authenticate({})
        
        # Add test emails
        provider.add_test_email(
            email_id="test_fb",
            subject="Facebook notification",
            sender="notification@facebookmail.com",
            sender_domain="facebookmail.com",
            received_at=datetime.now() - timedelta(days=180),
        )
        
        agent = EmailCleanupAgent(provider, dry_run=True)
        results = agent.cleanup(max_emails=10)
        
        # Check that email is still in provider
        assert len(provider.get_emails()) == 1
        assert len(results["to_delete"]) == 1
    
    def test_cleanup_summary(self):
        """Test cleanup generates valid summary."""
        provider = MockEmailProvider()
        provider.authenticate({})
        
        # Add mixed emails
        provider.add_test_email(
            email_id="test_1",
            subject="Facebook",
            sender="notification@facebookmail.com",
            sender_domain="facebookmail.com",
            received_at=datetime.now() - timedelta(days=180),
        )
        
        provider.add_test_email(
            email_id="test_2",
            subject="Work",
            sender="alice@company.com",
            sender_domain="company.com",
            received_at=datetime.now() - timedelta(days=1),
        )
        
        agent = EmailCleanupAgent(provider, dry_run=True)
        results = agent.cleanup()
        
        assert results["total_processed"] == 2
        assert len(results["to_delete"]) >= 1
        assert len(results["to_keep"]) >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
