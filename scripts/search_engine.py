"""
Search engine for the Apple Message Sync Investigation project.
"""

from pathlib import Path


class SearchEngine:
    """
    Performs searches against the decoded Apple unified log.
    """

    def __init__(self, log_file: Path):

        self.log_file = log_file

    def validate_log_file(self) -> bool:
        """
        Verify the log file exists.
        """

        return self.log_file.exists()

    def get_log_file_size(self) -> int:
        """
        Return the log file size in bytes.
        """

        return self.log_file.stat().st_size