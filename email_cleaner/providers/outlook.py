"""
Outlook/Office 365 email provider using Microsoft Graph API.

Requires:
- azure-identity
- msgraph-core
- requests (for HTTP calls)
"""

from typing import List, Optional, Tuple
from datetime import datetime
import logging

from .base import EmailProvider
from ..models import Email


class OutlookProvider(EmailProvider):
    """Outlook/Office 365 provider using Microsoft Graph API."""
    
    def __init__(self, tenant_id: Optional[str] = None, client_id: Optional[str] = None):
        """Initialize Outlook provider.
        
        Args:
            tenant_id: Azure tenant ID (optional, uses default if not provided)
            client_id: Azure application ID (optional, uses default if not provided)
        """
        self.tenant_id = tenant_id or "common"
        self.client_id = client_id
        self.client = None
        self.authenticated = False
        self.logger = logging.getLogger("EmailCleaner.Outlook")
    
    def authenticate(self, credentials: dict) -> bool:
        """Authenticate with Microsoft Graph API.
        
        Args:
            credentials: Dict with authentication options:
                - 'method': 'interactive', 'device_code', or 'client_credentials'
                - 'client_id': Application ID
                - 'client_secret': Application secret (for client_credentials)
                - 'scopes': List of scopes (default: ['Mail.ReadWrite', 'Mail.Send'])
                
        Returns:
            bool: True if authentication successful
        """
        try:
            from azure.identity import (
                InteractiveBrowserCredential,
                DeviceCodeCredential,
                ClientSecretCredential,
            )
            from msgraph.core import GraphClient
        except ImportError:
            self.logger.error(
                "Microsoft Graph dependencies not installed. "
                "Run: pip install azure-identity msgraph-core"
            )
            return False
        
        try:
            method = credentials.get("method", "interactive")
            scopes = credentials.get("scopes", ["Mail.ReadWrite", "Mail.Send"])
            
            if method == "interactive":
                credential = InteractiveBrowserCredential(
                    tenant_id=self.tenant_id,
                    client_id=credentials.get("client_id"),
                )
            elif method == "device_code":
                credential = DeviceCodeCredential(
                    tenant_id=self.tenant_id,
                    client_id=credentials.get("client_id"),
                )
            elif method == "client_credentials":
                credential = ClientSecretCredential(
                    tenant_id=self.tenant_id,
                    client_id=credentials.get("client_id"),
                    client_secret=credentials.get("client_secret"),
                )
            else:
                self.logger.error(f"Unknown authentication method: {method}")
                return False
            
            self.client = GraphClient(credential=credential, scopes=scopes)
            self.authenticated = True
            self.logger.info("Successfully authenticated with Microsoft Graph")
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
        """Fetch emails from Outlook.
        
        Args:
            max_results: Maximum emails to fetch
            after: Only get emails after this date
            before: Only get emails before this date
            query: OData filter query
            
        Returns:
            List of Email objects
        """
        if not self.authenticated:
            self.logger.warning("Not authenticated. Call authenticate() first.")
            return []
        
        try:
            emails = []
            
            # Build filter query
            filters = []
            if after:
                after_str = after.isoformat() + "Z"
                filters.append(f"receivedDateTime ge {after_str}")
            if before:
                before_str = before.isoformat() + "Z"
                filters.append(f"receivedDateTime le {before_str}")
            
            if query:
                filters.append(query)
            
            # Build request
            request_url = "/me/mailFolders/inbox/messages"
            params = {
                "$top": min(max_results, 250),  # Graph API max is 250
                "$select": (
                    "id,subject,from,receivedDateTime,"
                    "hasAttachments,isRead,categories,flag"
                ),
                "$orderby": "receivedDateTime desc",
            }
            
            if filters:
                params["$filter"] = " and ".join(filters)
            
            # Make request
            response = self.client.get(request_url, params=params)
            
            if response.status_code != 200:
                self.logger.error(f"Failed to fetch emails: {response.status_code}")
                return []
            
            data = response.json()
            
            # Parse emails
            for msg in data.get("value", []):
                email = self._parse_email(msg)
                if email:
                    emails.append(email)
            
            self.logger.info(f"Fetched {len(emails)} emails from Outlook")
            return emails
            
        except Exception as e:
            self.logger.error(f"Error fetching emails: {str(e)}")
            return []
    
    def move_to_trash(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Move emails to trash/deleted folder.
        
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
            # Get deleted items folder ID
            trash_folder_id = self._get_folder_id("deleteditems")
            if not trash_folder_id:
                self.logger.error("Could not find Deleted Items folder")
                return 0, email_ids
            
            for email_id in email_ids:
                try:
                    request_body = {"destinationId": trash_folder_id}
                    response = self.client.post(
                        f"/me/messages/{email_id}/move",
                        json=request_body,
                    )
                    
                    if response.status_code == 200:
                        success += 1
                    else:
                        failed.append(email_id)
                        
                except Exception as e:
                    self.logger.warning(f"Failed to move {email_id}: {str(e)}")
                    failed.append(email_id)
            
            self.logger.info(f"Moved {success} emails to trash, {len(failed)} failed")
            return success, failed
            
        except Exception as e:
            self.logger.error(f"Error moving emails to trash: {str(e)}")
            return 0, email_ids
    
    def restore_from_trash(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Restore emails from deleted items folder.
        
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
            # Get inbox folder ID
            inbox_folder_id = self._get_folder_id("inbox")
            if not inbox_folder_id:
                self.logger.error("Could not find Inbox folder")
                return 0, email_ids
            
            for email_id in email_ids:
                try:
                    request_body = {"destinationId": inbox_folder_id}
                    response = self.client.post(
                        f"/me/messages/{email_id}/move",
                        json=request_body,
                    )
                    
                    if response.status_code == 200:
                        success += 1
                    else:
                        failed.append(email_id)
                        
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
                    response = self.client.delete(f"/me/messages/{email_id}")
                    
                    if response.status_code == 204:  # No content = success
                        success += 1
                    else:
                        failed.append(email_id)
                        
                except Exception as e:
                    self.logger.warning(f"Failed to delete {email_id}: {str(e)}")
                    failed.append(email_id)
            
            self.logger.info(f"Permanently deleted {success} emails, {len(failed)} failed")
            return success, failed
            
        except Exception as e:
            self.logger.error(f"Error permanently deleting emails: {str(e)}")
            return 0, email_ids
    
    def archive(self, email_ids: List[str]) -> Tuple[int, List[str]]:
        """Archive emails by moving to Archive folder.
        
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
            # Get archive folder ID
            archive_folder_id = self._get_folder_id("archive")
            
            if not archive_folder_id:
                # If no archive folder, create one or use a custom folder
                self.logger.warning("Archive folder not found, attempting to use All Mail")
                archive_folder_id = self._get_folder_id("allitems")
            
            if not archive_folder_id:
                self.logger.error("Could not find suitable archive folder")
                return 0, email_ids
            
            for email_id in email_ids:
                try:
                    request_body = {"destinationId": archive_folder_id}
                    response = self.client.post(
                        f"/me/messages/{email_id}/move",
                        json=request_body,
                    )
                    
                    if response.status_code == 200:
                        success += 1
                    else:
                        failed.append(email_id)
                        
                except Exception as e:
                    self.logger.warning(f"Failed to archive {email_id}: {str(e)}")
                    failed.append(email_id)
            
            self.logger.info(f"Archived {success} emails, {len(failed)} failed")
            return success, failed
            
        except Exception as e:
            self.logger.error(f"Error archiving emails: {str(e)}")
            return 0, email_ids
    
    def _parse_email(self, msg: dict) -> Optional[Email]:
        """Parse Microsoft Graph message into Email object.
        
        Args:
            msg: Message data from Graph API
            
        Returns:
            Email object or None if parsing fails
        """
        try:
            email_id = msg.get("id")
            subject = msg.get("subject", "")
            
            from_addr = msg.get("from", {})
            sender = from_addr.get("emailAddress", {}).get("address", "unknown")
            sender_domain = sender.split("@")[1] if "@" in sender else "unknown"
            
            received_at_str = msg.get("receivedDateTime", "")
            received_at = datetime.fromisoformat(received_at_str.replace("Z", "+00:00"))
            
            return Email(
                id=email_id,
                subject=subject,
                sender=sender,
                sender_domain=sender_domain,
                received_at=received_at,
                opened=not msg.get("isRead", False),  # isRead means it's been opened
                has_attachments=msg.get("hasAttachments", False),
                has_unsubscribe=False,  # Would need to parse body
                is_starred=msg.get("flag", {}).get("flagStatus") == "flagged",
                labels=msg.get("categories", []),
                thread_count=1,  # Graph doesn't provide this directly
            )
            
        except Exception as e:
            self.logger.warning(f"Failed to parse email: {str(e)}")
            return None
    
    def _get_folder_id(self, folder_name: str) -> Optional[str]:
        """Get folder ID by name.
        
        Args:
            folder_name: Folder name (inbox, deleteditems, archive, etc.)
            
        Returns:
            Folder ID or None if not found
        """
        try:
            # Map common folder names to wellKnownFolders
            well_known_folders = {
                "inbox": "inbox",
                "deleteditems": "deleteditems",
                "archive": "archive",
                "allitems": "allitems",
                "drafts": "drafts",
                "sent": "sentitems",
                "spam": "junkemail",
            }
            
            folder_key = well_known_folders.get(folder_name.lower(), folder_name)
            
            # Try well-known folder first
            response = self.client.get(f"/me/mailFolders/{folder_key}")
            
            if response.status_code == 200:
                return response.json().get("id")
            
            # If not found, search for it
            response = self.client.get(
                "/me/mailFolders",
                params={"$filter": f"displayName eq '{folder_name}'"},
            )
            
            if response.status_code == 200:
                folders = response.json().get("value", [])
                if folders:
                    return folders[0].get("id")
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Error getting folder ID for {folder_name}: {str(e)}")
            return None
