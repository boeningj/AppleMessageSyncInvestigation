"""
Configuration loading for the Apple Message Sync Investigation project.
"""

from pathlib import Path

# ---------------------------------------------------------------------
# Project Directories
# ---------------------------------------------------------------------

# Start from this script's location (scripts/) and navigate up to the
# project root so the application works regardless of where it is installed.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

LOGS_DIR = PROJECT_ROOT / "logs"
OUTPUT_DIR = PROJECT_ROOT / "output"

#SEARCH_TERMS_FILE = PROJECT_ROOT / "search_terms.txt"
SEARCH_TERMS_FILE = PROJECT_ROOT / "search_terms_messages_sync.txt"
EXCLUDE_TERMS_FILE = PROJECT_ROOT / "exclude_terms.txt"
REQUIRED_FILTERS_FILE = PROJECT_ROOT / "required_filters.txt"
LOG_FILE = LOGS_DIR / "system_logs.jsonl"
SEARCH_RESULTS_FILE = OUTPUT_DIR / "search_results.txt"


def load_terms(config_file: Path) -> list[str]:
    """
    Load terms from a text file.

    Blank lines are ignored.
    """

    terms = []

    with config_file.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()

            if line:
                terms.append(line)

    return terms