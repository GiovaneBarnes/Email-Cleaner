# Quick Start Guide

## Installation

```bash
cd Email-Cleaner
pip install -r requirements.txt
```

## Run Demo (No Setup Required)

```bash
python -m email_cleaner.cli demo
```

This creates:
- 6 test emails with different characteristics
- Classification results (what would be deleted)
- Audit logs in `demo_logs/`
- Deletion manifest for recovery reference
- Summary statistics

## Try It in Python

```python
from email_cleaner import EmailCleanupAgent, MockEmailProvider
from datetime import datetime, timedelta

# Create mock provider
provider = MockEmailProvider()
provider.authenticate({})

# Add test emails
now = datetime.now()

# Old Facebook notification (will be deleted)
provider.add_test_email(
    email_id="fb_001",
    subject="Your friend commented on your post",
    sender="notification@facebookmail.com",
    sender_domain="facebookmail.com",
    received_at=now - timedelta(days=180),
)

# Recent work email with attachment (will be kept)
provider.add_test_email(
    email_id="work_001",
    subject="Q2 Report",
    sender="alice@company.com",
    sender_domain="company.com",
    received_at=now - timedelta(days=1),
    has_attachments=True,
)

# Create agent
agent = EmailCleanupAgent(
    provider=provider,
    dry_run=True,  # Preview mode
)

# Run cleanup
results = agent.cleanup(max_emails=100)

# View results
print(f"Emails to delete: {len(results['to_delete'])}")
print(f"Emails to keep: {len(results['to_keep'])}")

# Print summary
agent.print_summary()
```

## Run Tests

```bash
pytest tests/ -v
```

## Next: Implement Gmail Provider

To use with real Gmail:

1. Create Google Cloud Project
2. Enable Gmail API
3. Create OAuth 2.0 credentials
4. Implement `GmailProvider` class (based on `EmailProvider` interface)
5. Run cleanup with real emails

## Key Features

✅ **Dry Run by Default** - Preview changes before executing
✅ **Fully Audited** - Complete action history logged
✅ **Reversible** - Restore from deletion manifest
✅ **Explainable** - Every decision has reasoning
✅ **Safe** - Multi-layer guardrails protect important emails

## Configuration

Edit `config/default_rules.json` to customize deletion rules.

## Troubleshooting

**Q: How do I restore deleted emails?**
```python
agent.restore_emails(days_back=7)  # Last 7 days
```

**Q: How do I make it more/less aggressive?**
```python
# Less aggressive
engine = DecisionEngine(heuristic_threshold=6.0)

# More aggressive  
engine = DecisionEngine(heuristic_threshold=4.0)
```

**Q: What does dry run do?**
- Shows what would be deleted
- Generates audit logs
- Doesn't actually delete anything

## Files Generated

```
logs/
├── audit.log              # Human-readable log
├── deletion_manifest.jsonl    # Machine-readable deletion records
└── cleanup_stats.json     # Summary statistics
```

## More Information

See README.md for comprehensive documentation.
See IMPLEMENTATION_SUMMARY.md for technical details.
