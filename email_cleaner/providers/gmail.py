"""
Gmail provider using Google Gmail API.

Requires:
- google-auth-oauthlib
- google-auth-httplib2
- google-api-python-client
"""

from typing import List, Optional, Tuple
from datetime import datetime
import base64
import logging
import re

from .base import EmailProvider
from ..models import Email


class GmailProvider(EmailProvider):
    """Gmail provider using Google Gmail API."""
    
    def __init__(self):
        """Initialize Gmail provider."""
        self.service = None
        self.authenticated = False
        self.logger = logging.getLogger("EmailCleaner.Gmail")
    
    def authenticate(self, credentials: dict) -> bool:
        """Authenticate with Google Gmail API.
        
        Args:
            credentials: Dict with authentication options:
                - 'credentials_file': Path to credentials.json (from OAuth2 setup)
                - 'scopes': List of scopes (default: ['https://www.googleapis.com/auth/gmail.modify'])
                
        Returns:
            bool: True if authentication successful
        """
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.service_account import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
            import pickle
            import os
        except ImportError:
            self.logger.error(
                "Google Gmail dependencies not installed. "
                "Run: pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client"
            )
            return False
        
        try:
            credentials_file = credentials.get("credentials_file", "credentials.json")
            scopes = credentials.get(
                "scopes",
                ["https://www.googleapis.com/auth/gmail.modify"],
            )
            token_file = credentials.get("token_file", "token.pickle")
            
            creds = None
            
            # Load saved token if exists
            if os.path.exists(token_file):
                with open(token_file, "rb") as token:
                    creds = pickle.load(token)
            
            # If no valid credentials, get new ones
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not os.path.exists(credentials_file):
                        self.logger.error(
                            f"Credentials file not found: {credentials_file}\n"
                            "Please download OAuth2 credentials from Google Cloud Console"
                        )
                        return False
                    
                    flow = InstalledAppFlow.from_client_secrets_file(
                        credentials_file, scopes
                    )
                    creds = flow.run_local_server(port=0)
                
                # Save token for next run
                with open(token_file, "wb") as token:
                    pickle.dump(creds, token)
            
            self.service = build("gmail", "v1", credentials=creds)
            self.authenticated = True
            self.logger.info("Successfully authenticated with Gmail API")
            return True
            
        except Exception as e:
            self.logger.error(f"Authentication failed: {str(e)}")
            return False
    
    def get_emails(
        self,
        max_results: int = 100,
        after: Optional[datetime] = None,
        before: Optional[datetime] = None,
        query: Optional[str] = None,
    ) -> List[Email]:
        """Fetch emails from Gmail.
        
        Args:
            max_results: Maximum emails to fetch
            after: Only get emails after this date
            before: Only get emails before this date
            query: Gmail search query
            
        Returns:
            List of Email objects
        """
        if not self.authenticated:
            self.logger.warning("Not authenticated. Call authenticate() first.")
            return []
        
        try:
            emails = []
            
            # Build Gmail search query
            q_parts = []
            
            if query:
                q_parts.append(query)
            if after:
                # Gmail format: YYYY/MM/DD
                after_str = after.strftime("%Y/%m/%d")
                q_parts.append(f"after:{after_str}")
            if before:
                before_str = before.strftime("%Y/%m/%d")
                q_parts.append(f"before:{before_str}")
            
            q = " ".join(q_parts) if q_parts else None
            
            # Get message IDs
            results = self.service.users().messages().list(
                userId="me",
                q=q,
                maxResults=min(max_results, 100),
            ).execute()
            
            messages = results.get("messages", [])
            
            if not messages:
                self.logger.info("No messages found")
                return []
            
            # Fetch full message details
            for message in messages:
                msg_id = message["id"]
                try:
                    msg = self.service.users().messages().get(
                        userId="me",
                        id=msg_id,
                        format="full",
                    ).execute()
                    
                    email = self._parse_email(msg)
                    if email:
                        emails.append(email)
                        
                except Exception as e:
                    self.logger.warning(f"Failed to fetch message {msg_id}: {str(e)}")
            
            self.logger.info(f"Fetched {len(emails)} emails from Gmail")
            return emails
            
        except Exception as e:
            self.logger.error(f"Error fetching emails: {str(e)}")
            return []
    
    def move_to_trash(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Move emails to trash.
        
        Args:
            email_ids: List of email IDs
            
        Returns:
            Tuple of (successfully_moved, failed_ids)
        """
        if not self.authenticated:
            return 0, email_ids
        
        success = 0
        failed = []
        
        try:
            for email_id in email_ids:
                try:
                    self.service.users().messages().trash(
                        userId="me",
                        id=email_id,
                    ).execute()
                    success += 1
                    
                except Exception as e:
                    self.logger.warning(f"Failed to trash {email_id}: {str(e)}")
                    failed.append(email_id)
            
            self.logger.info(f"Moved {success} emails to trash, {len(failed)} failed")
            return success, failed
            
        except Exception as e:
            self.logger.error(f"Error moving emails to trash: {str(e)}")
            return 0, email_ids
    
    def restore_from_trash(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Restore emails from trash.
        
        Args:
            email_ids: List of email IDs to restore
            
        Returns:
            Tuple of (successfully_restored, failed_ids)
        """
        if not self.authenticated:
            return 0, email_ids
        
        success = 0
        failed = []
        
        try:
            for email_id in email_ids:
                try:
                    self.service.users().messages().untrash(
                        userId="me",
                        id=email_id,
                    ).execute()
                    success += 1
                    
                except Exception as e:
                    self.logger.warning(f"Failed to restore {email_id}: {str(e)}")
                    failed.append(email_id)
            
            self.logger.info(f"Restored {success} emails, {len(failed)} failed")
            return success, failed
            
        except Exception as e:
            self.logger.error(f"Error restoring emails: {str(e)}")
            return 0, email_ids
    
    def permanently_delete(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Permanently delete emails.
        
        Args:
            email_ids: List of email IDs to delete
            
        Returns:
            Tuple of (successfully_deleted, failed_ids)
        """
        if not self.authenticated:
            return 0, email_ids
        
        success = 0
        failed = []
        
        try:
            for email_id in email_ids:
                try:
                    self.service.users().messages().delete(
                        userId="me",
                        id=email_id,
                    ).execute()
                    success += 1
                    
                except Exception as e:
                    self.logger.warning(f"Failed to delete {email_id}: {str(e)}")
                    failed.append(email_id)
            
            self.logger.info(f"Permanently deleted {success} emails, {len(failed)} failed")
            return success, failed
            
        except Exception as e:
            self.logger.error(f"Error permanently deleting emails: {str(e)}")
            return 0, email_ids
    
    def archive(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Archive emails by removing from inbox.
        
        Args:
            email_ids: List of email IDs to archive
            
        Returns:
            Tuple of (successfully_archived, failed_ids)
        """
        if not self.authenticated:
            return 0, email_ids
        
        success = 0
        failed = []
        
        try:
            for email_id in email_ids:
                try:
                    self.service.users().messages().modify(
                        userId="me",
                        id=email_id,
                        body={"removeLabelIds": ["INBOX"]},
                    ).execute()
                    success += 1
                    
                except Exception as e:
                    self.logger.warning(f"Failed to archive {email_id}: {str(e)}")
                    failed.append(email_id)
            
            self.logger.info(f"Archived {success} emails, {len(failed)} failed")
            return success, failed
            
        except Exception as e:
            self.logger.error(f"Error archiving emails: {str(e)}")
            return 0, email_ids
    
    def _parse_email(self, msg: dict) -> Optional[Email]:
        """Parse Gmail message into Email object.
        
        Args:
            msg: Message data from Gmail API
            
        Returns:
            Email object or None if parsing fails
        """
        try:
            email_id = msg["id"]
            headers = msg["payload"]["headers"]
            
            # Extract headers
            subject = next((h["value"] for h in headers if h["name"] == "Subject"), "")
            sender = next((h["value"] for h in headers if h["name"] == "From"), "unknown")
            date_str = next((h["value"] for h in headers if h["name"] == "Date"), "")
            
            # Parse sender domain
            match = re.search(r"<(.+?)>", sender)
            if match:
                sender = match.group(1)
            sender_domain = sender.split("@")[1] if "@" in sender else "unknown"
            
            # Parse date
            from email.utils import parsedate_to_datetime
            try:
                received_at = parsedate_to_datetime(date_str)
            except:
                received_at = datetime.now()
            
            # Check for unsubscribe link
            has_unsubscribe = False
            has_attachments = msg["payload"].get("mimeType", "").startswith("multipart/")
            
            # Get labels
            labels = msg.get("labelIds", [])
            is_starred = "STARRED" in labels
            
            return Email(
                id=email_id,
                subject=subject,
                sender=sender,
                sender_domain=sender_domain,
                received_at=received_at,
                opened="UNREAD" not in labels,
                has_attachments=has_attachments,
                has_unsubscribe=has_unsubscribe,
                is_starred=is_starred,
                labels=labels,
                thread_count=1,
            )
            
        except Exception as e:
            self.logger.warning(f"Failed to parse email: {str(e)}")
            return None
