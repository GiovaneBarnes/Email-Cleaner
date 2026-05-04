# Provider Setup Guide

This guide shows how to set up Email Cleaner with different email providers.

## Quick Start - Mock Provider (No Setup Required)

```python
from email_cleaner import EmailCleanupAgent, MockEmailProvider

provider = MockEmailProvider()
provider.authenticate({})

agent = EmailCleanupAgent(provider, dry_run=True)
results = agent.cleanup()
```

No external dependencies needed!

---

## Gmail Setup

### Prerequisites

1. Google Cloud Project
2. Gmail API enabled
3. OAuth 2.0 credentials (Desktop app)

### Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable the Gmail API:
   - Search for "Gmail API"
   - Click "Enable"

### Step 2: Create OAuth 2.0 Credentials

1. Go to **Credentials** → **Create Credentials** → **OAuth Client ID**
2. Choose **Desktop application**
3. Download the JSON file and save as `credentials.json`

### Step 3: Install Dependencies

```bash
pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

Or with email-cleaner extras:

```bash
pip install email-cleaner[gmail]
```

### Step 4: Use Gmail Provider

```python
from email_cleaner import EmailCleanupAgent, GmailProvider

# First run will open browser for authentication
gmail = GmailProvider()
gmail.authenticate({
    "credentials_file": "credentials.json",
    "scopes": ["https://www.googleapis.com/auth/gmail.modify"]
})

agent = EmailCleanupAgent(gmail, dry_run=True)
results = agent.cleanup(batch_size=500)

# Print results
agent.print_summary()
```

**Files generated:**
- `token.pickle` - Saved authentication token
- `logs/audit.log` - Action log
- `logs/deletion_manifest.jsonl` - Recovery manifest

### Step 5: Restore Emails (if needed)

```python
# Restore emails deleted in last 7 days
restore_results = agent.restore_emails(days_back=7)
print(f"Restored: {restore_results['restored']} emails")
```

---

## Outlook/Office 365 Setup

### Prerequisites

1. Azure/Office 365 account
2. Azure app registration
3. Necessary permissions

### Step 1: Register Azure Application

1. Go to [Azure Portal](https://portal.azure.com/)
2. **Azure Active Directory** → **App registrations** → **New registration**
3. Name: "Email Cleaner"
4. Supported account types: "Accounts in this organizational directory only"
5. Click **Register**

### Step 2: Grant Permissions

1. In your app, go to **API permissions**
2. Click **Add a permission**
3. Select **Microsoft Graph**
4. Choose **Delegated permissions**
5. Add these permissions:
   - `Mail.ReadWrite`
   - `Mail.Send`
6. Click **Grant admin consent** (if you have permissions)

### Step 3: Create Client Secret (Optional)

For non-interactive setup:

1. Go to **Certificates & secrets**
2. Click **New client secret**
3. Copy the secret (only visible once)

### Step 4: Install Dependencies

```bash
pip install azure-identity msgraph-core
```

Or with email-cleaner extras:

```bash
pip install email-cleaner[outlook]
```

### Step 5: Use Outlook Provider

**Interactive (Browser-based auth):**

```python
from email_cleaner import EmailCleanupAgent, OutlookProvider

outlook = OutlookProvider(
    tenant_id="your-tenant-id",
    client_id="your-client-id"
)

outlook.authenticate({
    "method": "interactive",
    "client_id": "your-client-id",
})

agent = EmailCleanupAgent(outlook, dry_run=True)
results = agent.cleanup()
agent.print_summary()
```

**Device Code Flow (for headless systems):**

```python
outlook.authenticate({
    "method": "device_code",
    "client_id": "your-client-id",
})
```

**Client Credentials (for automation):**

```python
outlook.authenticate({
    "method": "client_credentials",
    "client_id": "your-client-id",
    "client_secret": "your-client-secret",
})
```

### Step 6: Restore Emails

```python
# Restore emails from deleted items
restore_results = agent.restore_emails(days_back=7)
print(f"Restored: {restore_results['restored']} emails")
```

---

## CLI Usage

### Using Mock Provider (Demo)

```bash
python -m email_cleaner.cli demo
```

### Gmail (Dry Run)

```bash
# Setup credentials first, then:
python -m email_cleaner.cli cleanup --dry-run --batch-size 500
```

### Gmail (Real Deletion)

```bash
# CAREFUL! This actually deletes emails
python -m email_cleaner.cli cleanup --no-dry-run --batch-size 500
```

### Restore Recently Deleted

```bash
# Restore emails deleted in last 7 days
python -m email_cleaner.cli restore --days 7
```

---

## Comparison: Mock vs Gmail vs Outlook

| Feature | Mock | Gmail | Outlook |
|---------|------|-------|---------|
| **Setup Required** | ❌ None | ✅ OAuth2 | ✅ Azure App |
| **Internet Required** | ❌ No | ✅ Yes | ✅ Yes |
| **Testing** | ✅ Easy | ⚠️ Use mock | ⚠️ Use mock |
| **Production Ready** | ✅ Yes | ✅ Yes | ✅ Yes |
| **Speed** | ⚡ Fast | 🐢 API limited | 🐢 API limited |
| **Rate Limit** | ❌ None | 🔥 500 QPS | 🔥 2000 QPS |

---

## Troubleshooting

### Gmail: "Credentials file not found"

Make sure you have `credentials.json` in the correct directory.

```python
gmail.authenticate({
    "credentials_file": "/absolute/path/to/credentials.json"
})
```

### Gmail: "Invalid OAuth credentials"

Delete `token.pickle` and re-authenticate:

```bash
rm token.pickle
```

Then re-run the code to get new credentials.

### Outlook: "Insufficient privileges"

You need admin consent for the app permissions. Contact your Azure admin or use device code flow.

### Outlook: "Folder not found"

The archive folder might not exist. The provider will try to use "All Mail" as fallback.

### General: "Not authenticated"

Always call `authenticate()` before using the provider:

```python
provider.authenticate({...})
if not provider.authenticated:
    raise Exception("Failed to authenticate")
```

---

## Environment Variables (Optional)

For CI/CD or automated setups:

```bash
# Gmail
export GMAIL_CREDENTIALS="/path/to/credentials.json"

# Outlook
export AZURE_TENANT_ID="your-tenant-id"
export AZURE_CLIENT_ID="your-client-id"
export AZURE_CLIENT_SECRET="your-secret"
```

Then in code:

```python
import os

# Gmail
gmail = GmailProvider()
gmail.authenticate({
    "credentials_file": os.getenv("GMAIL_CREDENTIALS")
})

# Outlook
outlook = OutlookProvider(
    tenant_id=os.getenv("AZURE_TENANT_ID"),
    client_id=os.getenv("AZURE_CLIENT_ID")
)
outlook.authenticate({
    "method": "client_credentials",
    "client_id": os.getenv("AZURE_CLIENT_ID"),
    "client_secret": os.getenv("AZURE_CLIENT_SECRET"),
})
```

---

## Security Best Practices

✅ **Never commit credentials files**
- Add to `.gitignore`: `credentials.json`, `token.pickle`, `.env`

✅ **Use OAuth 2.0 for user apps**
- More secure than passwords
- Scoped permissions
- Easy token refresh

✅ **Use service accounts for automation**
- Client credentials flow for scheduled jobs
- Store secrets in secure vaults
- Rotate secrets regularly

✅ **Review logs regularly**
- Check `logs/audit.log` for unexpected activity
- Review `logs/deletion_manifest.jsonl` for false positives

✅ **Start with dry run**
- Always test with `dry_run=True` first
- Review deletion predictions
- Only use `dry_run=False` when confident

---

## Next Steps

1. Choose your provider (Mock for testing, Gmail/Outlook for production)
2. Follow setup steps above
3. Run demo/test in dry run mode
4. Review audit logs
5. Execute real cleanup when confident

See [README.md](README.md) for general usage and configuration.
