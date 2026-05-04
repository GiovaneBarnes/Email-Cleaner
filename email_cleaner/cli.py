#!/usr/bin/env python3
"""
Email Cleaner CLI - Safe email cleanup with audit trail and reversibility.

Usage:
    python -m email_cleaner.cli cleanup [--dry-run] [--batch-size N] [--max-emails N]
    python -m email_cleaner.cli restore [--days N]
    python -m email_cleaner.cli demo
"""

import argparse
import sys
from datetime import datetime, timedelta

from email_cleaner import EmailCleanupAgent, MockEmailProvider
from email_cleaner.models import Email


def demo_cleanup():
    """Run demo cleanup with mock data."""
    print("\n" + "=" * 70)
    print("EMAIL CLEANER - DEMO MODE")
    print("=" * 70)
    print("\nDemo: Processing test emails with classification engine\n")
    
    # Create mock provider with test data
    provider = MockEmailProvider()
    provider.authenticate({})
    
    # Add test emails
    now = datetime.now()
    
    # Email 1: Old Facebook notification (should delete)
    provider.add_test_email(
        email_id="test_001",
        subject="Your friend commented on your post",
        sender="notification@facebookmail.com",
        sender_domain="facebookmail.com",
        received_at=now - timedelta(days=180),
        labels=["INBOX"],
    )
    
    # Email 2: Recent work email with attachments (should keep)
    provider.add_test_email(
        email_id="test_002",
        subject="Q2 Financial Report",
        sender="finance@mycompany.com",
        sender_domain="mycompany.com",
        received_at=now - timedelta(days=5),
        has_attachments=True,
        labels=["WORK"],
    )
    
    # Email 3: Old newsletter (should delete)
    provider.add_test_email(
        email_id="test_003",
        subject="Weekly Digest - Tech News",
        sender="newsletter@techsite.com",
        sender_domain="techsite.com",
        received_at=now - timedelta(days=90),
        has_unsubscribe=True,
        labels=["INBOX"],
    )
    
    # Email 4: Bank statement (should protect)
    provider.add_test_email(
        email_id="test_004",
        subject="Your Monthly Bank Statement",
        sender="noreply@mybank.com",
        sender_domain="mybank.com",
        received_at=now - timedelta(days=30),
        has_attachments=True,
        labels=["IMPORTANT"],
    )
    
    # Email 5: Old promotion (should delete)
    provider.add_test_email(
        email_id="test_005",
        subject="50% OFF - Limited Time Offer!",
        sender="promo@retailstore.com",
        sender_domain="retailstore.com",
        received_at=now - timedelta(days=45),
        labels=["PROMOTIONS"],
    )
    
    # Email 6: Recently opened email (should keep)
    provider.add_test_email(
        email_id="test_006",
        subject="Let's catch up for lunch?",
        sender="friend@email.com",
        sender_domain="email.com",
        received_at=now - timedelta(days=2),
        opened=True,
        labels=["INBOX"],
    )
    
    print(f"Added 6 test emails to mock provider\n")
    
    # Create agent and run cleanup
    agent = EmailCleanupAgent(
        provider=provider,
        dry_run=True,  # Always dry run for demo
        log_dir="demo_logs",
    )
    
    print("Running DRY RUN (no emails will be deleted):\n")
    results = agent.cleanup(batch_size=10, max_emails=100)
    
    # Print results
    print("\n" + "=" * 70)
    print("CLEANUP RESULTS (DRY RUN)")
    print("=" * 70)
    print(f"\nTotal Processed: {results['total_processed']}")
    print(f"Emails to DELETE: {len(results['to_delete'])}")
    print(f"Emails to ARCHIVE: {len(results['to_archive'])}")
    print(f"Emails to KEEP: {len(results['to_keep'])}")
    print(f"Protected Emails: {len(results['protected'])}")
    
    if results['to_delete']:
        print("\n📋 Marked for Deletion:")
        for eid in results['to_delete']:
            email = provider.emails[eid]
            print(f"  - {eid}: {email.subject}")
            print(f"    From: {email.sender} ({email.age_days} days old)")
    
    if results['to_keep']:
        print("\n✅ Kept:")
        for eid in results['to_keep']:
            email = provider.emails[eid]
            print(f"  - {eid}: {email.subject}")
            print(f"    From: {email.sender}")
    
    if results['errors']:
        print(f"\n❌ Errors: {len(results['errors'])}")
    
    print("\n" + "=" * 70)
    agent.print_summary()
    
    print("\n✅ Demo complete! Check 'demo_logs/' for audit trail and manifest.")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Email Cleaner - Safe, reversible email cleanup agent"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Demo command
    demo_parser = subparsers.add_parser("demo", help="Run demo with test data")
    
    # Cleanup command
    cleanup_parser = subparsers.add_parser("cleanup", help="Run email cleanup")
    cleanup_parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Don't actually delete emails (default: True)",
    )
    cleanup_parser.add_argument(
        "--no-dry-run",
        dest="dry_run",
        action="store_false",
        help="Actually delete emails (CAREFUL!)",
    )
    cleanup_parser.add_argument(
        "--batch-size",
        type=int,
        default=500,
        help="Process emails in batches of this size",
    )
    cleanup_parser.add_argument(
        "--max-emails",
        type=int,
        help="Maximum total emails to process",
    )
    
    # Restore command
    restore_parser = subparsers.add_parser("restore", help="Restore recently deleted emails")
    restore_parser.add_argument(
        "--days",
        type=int,
        default=7,
        help="Restore emails deleted in the last N days (default: 7)",
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    if args.command == "demo":
        demo_cleanup()
    else:
        print(f"Command '{args.command}' requires Gmail/Outlook provider setup")
        print("See README.md for authentication setup instructions")


if __name__ == "__main__":
    main()
