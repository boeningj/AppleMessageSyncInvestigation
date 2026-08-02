"""
search_logs.py

Searches Apple's unified log JSONL export for Messages in iCloud
synchronization errors.

Author: Jonathan Boening
"""

from pathlib import Path 
from datetime import datetime

# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

INPUT_FILE = Path(
    r"E:\iPhoneBackup\20260731-PreSync\00008120-001C30C6368BC01E\UnifiedLogs\system_logs.jsonl"
)

OUTPUT_FILE = Path("messages_matches.jsonl")

SEARCH_TERMS = [
    "MessagesCloudSync",
    "SyncCoordinatorError",
    "CloudKit",
    "CKError",
    "imagent",
    "cloudd",
    "com.apple.Messages",
]