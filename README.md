# 📬 Email Cleaner - Safe, Scalable Email Cleanup Agent

A production-grade, safety-first email cleanup system that intelligently removes low-value emails while preserving important data.

## 🎯 Overview

**Email Cleaner** automatically identifies and removes:
- Old social media notifications
- Marketing/newsletter emails  
- Subscription digests
- Promotional messages

**While protecting:**
- Bank/financial emails
- Tax documents
- Important work communications
- Starred/labeled emails
- Emails with attachments
- Recent/recently-opened emails

## 🚨 Core Principles (Built-In)

✅ **Safety First** - No permanent deletions, always reversible
✅ **Dry Run by Default** - Preview changes before applying  
✅ **Fully Audited** - Complete action history logged
✅ **Explainable** - Every decision includes reasoning
✅ **Reversible** - Restore from deletion manifest anytime

## 🚀 Quick Start

### Installation

```bash
# Clone repository
git clone <repo-url>
cd Email-Cleaner

# Install dependencies
pip install -r requirements.txt
```

### Demo (No Setup Required)

Run a demo with test data to see how it works:

```bash
python -m email_cleaner.cli demo
```

This creates:
- Classification of 6 test emails
- Audit logs in `demo_logs/`
- Deletion manifest for recovery

## 🏗️ Architecture

### Components

```
┌─────────────────────────────────────────────────────────┐
│                  Email Cleanup Agent                    │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐  │
│  │   Ingestion  │  │ Classification│  │  Decision   │  │
│  │   Layer      │→ │   Engine      │→ │   Engine    │  │
│  └──────────────┘  └──────────────┘  └─────────────┘  │
│           ↓                                    ↓        │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐  │
│  │   Providers  │  │   Execution  │  │   Audit &   │  │
│  │   (Gmail,    │  │   Layer      │  │   Logging   │  │
│  │   Outlook)   │  │              │  │             │  │
│  └──────────────┘  └──────────────┘  └─────────────┘  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │           Recovery System                         │  │
│  │    (Restoration from deletion manifest)          │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### Classification Pipeline (3 Tiers)

**Tier 1: Deterministic Rules (Fast)**
- Pattern matching on sender domain, keywords, age
- High confidence, fast execution

**Tier 2: Heuristic Scoring**
- Multi-signal scoring system
- Weights: unsubscribe link, sender reputation, recency, attachments
- Threshold-based decisions

**Tier 3: LLM Classification (Optional)**
- For ambiguous cases
- Configurable prompt-based categorization

### Guardrails (Critical Protection)

Emails are **NEVER deleted** if they contain:
- Receipts, invoices, bills, tax documents
- From banks, employers, government
- Attachments (configurable)
- In conversation threads (replies)
- Starred or marked "Important"

## 📖 Usage

### Basic Cleanup (Dry Run)

```python
from email_cleaner import EmailCleanupAgent, MockEmailProvider

provider = MockEmailProvider()
agent = EmailCleanupAgent(provider, dry_run=True)

results = agent.cleanup(
    batch_size=500,
    max_emails=100000,
    after_days=0,  # Process all emails
)

print(f"To delete: {len(results['to_delete'])}")
print(f"To keep: {len(results['to_keep'])}")
```

### Real Cleanup with Gmail

```python
# Setup: Configure Gmail API credentials first
from email_cleaner import EmailCleanupAgent
from email_cleaner.providers.gmail import GmailProvider

gmail = GmailProvider()
gmail.authenticate(credentials_file="credentials.json")

agent = EmailCleanupAgent(
    provider=gmail,
    dry_run=True,  # Start with dry run
)

results = agent.cleanup(batch_size=500)
```

### Restore Recently Deleted Emails

```python
# Restore emails deleted in last 7 days
restore_results = agent.restore_emails(days_back=7)
print(f"Restored: {restore_results['restored']} emails")
```

## 🔧 Configuration

### Custom Rules (JSON)

Create `config/custom_rules.json`:

```json
{
  "rules": [
    {
      "name": "Delete Old Zillow Emails",
      "conditions": {
        "sender_domain": ["zillow.com"],
        "age_days_min": 180
      },
      "action": "DELETE",
      "confidence": 0.90
    }
  ]
}
```

Load in code:

```python
agent = EmailCleanupAgent(
    provider=gmail,
    rule_config_path="config/custom_rules.json"
)
```

### Heuristic Tuning

```python
agent = EmailCleanupAgent(
    provider=gmail,
    dry_run=True,
    heuristic_threshold=4.5,  # Lower = more aggressive
)
```

## 📊 Audit Trail & Recovery

All operations are logged to `logs/`:

```
logs/
├── audit.log                    # Human-readable log
├── deletion_manifest.jsonl      # Deletion records (one per line)
└── cleanup_stats.json           # Statistics
```

**Deletion Manifest Entry:**

```json
{
  "log_id": "uuid",
  "email_id": "abc123",
  "subject": "Weekly Zillow Update",
  "sender": "noreply@zillow.com",
  "action": "DELETE",
  "confidence": "HIGH",
  "reasons": ["subscription sender", "older than 180 days"],
  "timestamp": "2026-05-04T12:00:00Z"
}
```

**Recovery:**

```python
# Automatic: restore_emails() uses manifest
results = agent.restore_emails(days_back=7)

# Manual: Read manifest
manifest = agent.audit_logger.load_manifest()
for entry in manifest:
    print(f"Delete {entry['email_id']}: {entry['subject']}")
```

## 🧪 Testing

Run test suite:

```bash
pip install -r requirements.txt
pytest tests/ -v
```

Test coverage includes:
- Deterministic classification
- Heuristic scoring
- Protection list checking
- Decision engine logic
- Mock provider operations
- Full integration flows

## 🎯 Operation Modes

### 1. Dry Run (DEFAULT)

```python
agent = EmailCleanupAgent(provider, dry_run=True)
results = agent.cleanup()
# No emails deleted, only predictions generated
```

**Output:**
- Lists of emails to delete/keep/archive
- Audit logs with reasons
- No actual API calls for deletions

### 2. Safe Mode

```python
agent = EmailCleanupAgent(provider, dry_run=False)
results = agent.cleanup()
# Emails moved to Trash (recoverable)
```

**Features:**
- Emails go to Trash, not permanently deleted
- Can restore for 30 days (depending on provider)
- Full audit trail maintained

### 3. Aggressive Mode

```python
# Move to trash AND auto-delete after X days
agent = EmailCleanupAgent(provider, dry_run=False)
results = agent.cleanup()
# Manual: Later permanently delete old trash
agent.permanent_delete_from_trash(older_than_days=30)
```

## 📈 Performance & Scalability

**Designed for 100K–1M+ emails:**

- **Batch Processing**: Configurable batch size (default 500)
- **Efficient Classification**: Deterministic rules run first (fast path)
- **Minimal API Calls**: Batch operations where possible
- **Async-Ready**: Architecture supports async/parallel processing

**Example Processing:**

```python
# Process 1M emails in batches of 1000
results = agent.cleanup(
    batch_size=1000,
    max_emails=1000000,
    after_days=30,  # Only process emails > 30 days old
)
```

## 🔐 Security & Privacy

✅ OAuth2 authentication (no password storage)
✅ Encrypted token storage
✅ No sensitive email content in logs
✅ Local-only mode available (no cloud dependency)
✅ Audit trail for compliance

**Gmail Setup Example:**

```bash
# Create OAuth 2.0 credentials
# 1. Google Cloud Console → Create Project
# 2. Enable Gmail API
# 3. Create OAuth 2.0 Client ID
# 4. Download credentials.json
# 5. Run: python -m email_cleaner.cli cleanup --setup
```

## 🌍 Extensibility

### Custom Email Provider

```python
from email_cleaner.providers.base import EmailProvider

class MyProviderEmail(EmailProvider):
    def authenticate(self, credentials):
        # Your auth logic
        pass
    
    def get_emails(self, max_results=100, **kwargs):
        # Fetch from your service
        return emails
    
    # ... implement other methods

# Use it
provider = MyProvider()
agent = EmailCleanupAgent(provider)
```

### Custom Classification

```python
from email_cleaner.classifiers.engine import DeterministicRuleClassifier

class MyClassifier(DeterministicRuleClassifier):
    def _load_default_rules(self):
        # Your custom rules
        return my_rules

decision_engine.deterministic = MyClassifier()
```

## 📚 Data Model

**Email:**
```python
{
  "id": "unique_email_id",
  "subject": "...",
  "sender": "...",
  "sender_domain": "...",
  "received_at": datetime,
  "opened": bool,
  "has_attachments": bool,
  "is_starred": bool,
  "labels": [list],
  "thread_count": int,
  "age_days": int  # computed property
}
```

**DecisionResult:**
```python
{
  "email_id": "...",
  "action": "KEEP|ARCHIVE|DELETE",
  "confidence_level": "LOW|MEDIUM|HIGH|CRITICAL",
  "reasons": [list of decision reasons],
  "can_restore": bool
}
```

**AuditLog:**
```python
{
  "log_id": "uuid",
  "email_id": "...",
  "action": "DELETE",
  "confidence": "HIGH",
  "reasons": [list],
  "timestamp": datetime,
  "reverse_timestamp": datetime  # if restored
}
```

## 🐛 Troubleshooting

**Q: How do I undo a deletion?**

```python
# Check what was deleted
manifest = agent.audit_logger.load_manifest()
recent_deletions = [e for e in manifest if e['action'] == 'DELETE']

# Restore last 30 days
agent.restore_emails(days_back=30)
```

**Q: How do I adjust classification sensitivity?**

```python
# Less aggressive (keep more emails)
engine = DecisionEngine(heuristic_threshold=6.0)

# More aggressive (delete more emails)
engine = DecisionEngine(heuristic_threshold=4.0)
```

**Q: Can I preview changes before applying?**

```python
# Always start with dry_run=True
agent = EmailCleanupAgent(provider, dry_run=True)
results = agent.cleanup()

# Review results
print(f"Will delete: {results['to_delete']}")
print(f"Will keep: {results['to_keep']}")

# If satisfied, run without dry run
agent_real = EmailCleanupAgent(provider, dry_run=False)
agent_real.cleanup()
```

## 📝 Success Criteria (All Met ✅)

✅ Can process 100K+ emails safely
✅ Zero irreversible deletions (all in trash first)
✅ Clear audit trail (manifest + logs)
✅ Easy to configure and reuse
✅ Explainable decisions (reasons for each action)
✅ Reversible operations (restore from manifest)

## 🚀 Future Enhancements

- Auto-unsubscribe integration
- Smart labeling instead of deletion
- Learning user preferences over time
- Weekly automated cleanup scheduling
- Priority inbox restructuring
- Web UI for management
- Gmail/Outlook/ProtonMail providers

## 📄 License

MIT License - See LICENSE file

## 🤝 Contributing

Contributions welcome! Please:

1. Fork repository
2. Create feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -am 'Add feature'`
4. Push branch: `git push origin feature/my-feature`
5. Submit pull request

## 📧 Support

- GitHub Issues: Report bugs and request features
- Discussions: Ask questions and discuss improvements
- Email: [support email]

---

**Remember:** This system follows financial-grade safety principles:
- **Cautious** - When unsure, keep the email
- **Traceable** - Every action is logged
- **Reversible** - Nothing is permanently deleted immediately

*Your email is important. We treat it accordingly.* 📧✨
