"""Email provider implementations."""

from .base import EmailProvider, MockEmailProvider

try:
    from .gmail import GmailProvider
except ImportError:
    GmailProvider = None

try:
    from .outlook import OutlookProvider
except ImportError:
    OutlookProvider = None

__all__ = ["EmailProvider", "MockEmailProvider"]

if GmailProvider:
    __all__.append("GmailProvider")

if OutlookProvider:
    __all__.append("OutlookProvider")
