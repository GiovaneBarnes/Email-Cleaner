# 📬 Email Cleanup Agent – Design & Implementation Spec

## 🎯 Objective

Build a scalable, safe, and generic AI-powered agent that intelligently cleans up large volumes of email (100K–1M+ messages) while preserving important data.

The system must:

* Automatically identify low-value emails (subscriptions, notifications, promotions)
* Avoid deleting important or sensitive emails
* Be efficient at large scale
* Be reversible and auditable
* Be reusable for other users (open-source friendly)

---

## 🚨 Core Principles (NON-NEGOTIABLE)

### 1. Safety First

* **Never permanently delete emails immediately**
* All deletions must go through:

  * Trash → Retention Window → Permanent Delete
* Implement a **"dry run mode"** by default

### 2. Reversibility

* Every action must be:

  * Logged
  * Undoable
* Maintain a **deletion manifest** (JSON or DB)

### 3. Explainability

* Every deleted email must have a reason:

  * Example: `"Deleted because: sender=facebookmail.com AND category=promotion AND age>180 days"`

### 4. Least Privilege

* Only request minimum scopes (e.g., Gmail API read + modify, not full access if avoidable)

---

## 🧠 High-Level Architecture

### Components

1. **Email Ingestion Layer**

   * Connect via APIs (e.g., Gmail API, Microsoft Graph API)
   * Batch fetch emails (pagination required)

2. **Classification Engine**

   * Rule-based filtering (fast, deterministic)
   * Optional ML/LLM classification layer

3. **Decision Engine**

   * Determines:

     * KEEP
     * ARCHIVE
     * DELETE (soft delete)

4. **Execution Layer**

   * Applies actions via API
   * Rate-limited + retry-safe

5. **Audit & Logging System**

   * Stores:

     * Email ID
     * Action taken
     * Reason
     * Timestamp

6. **Recovery System**

   * Restore emails from Trash using manifest

---

## 🧹 Email Classification Strategy

### Tier 1: Deterministic Rules (Fast Path)

Use rule-based filtering first for performance.

#### Common Deletion Candidates:

* Social notifications:

  * facebookmail.com
  * instagram.com
* Marketing:

  * noreply@*, newsletter@*
* Subscription spam:

  * Zillow, LinkedIn digests, etc.
* Keywords:

  * "unsubscribe"
  * "weekly digest"
  * "promotions"

#### Example Rule:

```json
{
  "if": {
    "sender_domain": ["facebookmail.com", "instagram.com"],
    "age_days": "> 90"
  },
  "action": "DELETE"
}
```

---

### Tier 2: Heuristic Scoring

Assign a score to each email:

| Signal                         | Score |
| ------------------------------ | ----- |
| Has "unsubscribe"              | +3    |
| From known subscription sender | +4    |
| Opened recently                | -5    |
| Has attachments                | -4    |
| From human (not noreply)       | -6    |

Threshold:

* Score ≥ 5 → Delete Candidate

---

### Tier 3: LLM Classification (Optional)

Use an LLM only for ambiguous emails.

Prompt example:

```
Classify this email as:
IMPORTANT / PERSONAL / TRANSACTIONAL / PROMOTION / SPAM

Return JSON only.
```

---

## 🛡️ Guardrails (Critical)

### NEVER DELETE IF:

* Contains:

  * receipts
  * invoices
  * tax documents
* Sender is:

  * bank
  * employer domain
  * known contacts
* Email has:

  * attachments (configurable)
  * replies in thread
* Labeled:

  * "Important"
  * "Starred"

---

## ⚙️ Performance & Scalability

### Requirements:

* Handle 1M+ emails
* Process in batches (e.g., 500–1000 per request)
* Use async processing

### Strategies:

* Incremental scanning:

  * Start with oldest emails first
* Parallel workers
* Cache known sender classifications

---

## 🧪 Modes of Operation

### 1. Dry Run Mode (DEFAULT)

* No emails deleted
* Output:

  * List of candidates
  * Reasons
  * Stats

### 2. Safe Mode

* Move emails to Trash only

### 3. Aggressive Mode

* Trash + auto-delete after X days

---

## 📊 Observability

Track:

* Emails scanned
* Emails deleted
* False positives (user restored)
* Top sender domains deleted

---

## 🧾 Data Model Example

```json
{
  "email_id": "abc123",
  "subject": "Weekly Zillow Update",
  "sender": "noreply@zillow.com",
  "action": "DELETE",
  "confidence": 0.92,
  "reason": [
    "subscription sender",
    "contains unsubscribe",
    "older than 180 days"
  ],
  "timestamp": "2026-05-04T12:00:00Z"
}
```

---

## 🔄 Recovery Flow

* User selects:

  * Restore last 24h / 7d / custom range
* Agent:

  * Reads manifest
  * Calls API to restore emails from Trash

---

## 🔐 Security Considerations

* OAuth2 authentication
* Encrypt tokens at rest
* Never log sensitive email content
* Allow local-only mode (no cloud dependency)

---

## 🌍 Open Source Considerations

* Config-driven rules (YAML/JSON)
* Pluggable providers:

  * Gmail
  * Outlook
* CLI + optional UI
* No hardcoded personal logic

---

## 🚀 Future Enhancements

* Auto-unsubscribe integration
* Smart labeling instead of deletion
* Learning user preferences over time
* Weekly cleanup automation
* Priority inbox restructuring

---

## 🧠 Guidance for AI Assistant (Copilot / Claude)

When generating code for this project:

* Prefer:

  * clear, readable logic
  * modular architecture
  * testable components

* Avoid:

  * hardcoding rules
  * deleting emails without logging
  * synchronous processing for large datasets

* Always:

  * implement dry run first
  * include logging + rollback
  * prioritize safety over speed

---

## ✅ Success Criteria

* Can process 100K+ emails safely
* Zero irreversible deletions
* Clear audit trail
* Easy for others to configure and run

---

## Final Note

This system should behave like a **financial system**, not a script:

* cautious
* traceable
* reversible

If unsure → DO NOT DELETE.
