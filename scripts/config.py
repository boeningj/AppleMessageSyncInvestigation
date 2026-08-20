"""
Configuration loading for the Apple Message Sync Investigation project.
"""

from pathlib import Path
from search_engine import RequiredFilters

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
#SEARCH_TERMS_FILE = PROJECT_ROOT / "search_terms_context_database.txt"
EXCLUDE_TERMS_FILE = PROJECT_ROOT / "exclude_terms.txt"
REQUIRED_FILTERS_FILE = PROJECT_ROOT / "required_filters.txt"
LOG_FILE = LOGS_DIR / "system_logs.jsonl"
SEARCH_RESULTS_FILE = OUTPUT_DIR / "search_results.txt"
#CONTEXT_RESULTS_FILE = PROJECT_ROOT / "output" / "context_results_messages_sync.txt"
#CONTEXT_RESULTS_FILE = PROJECT_ROOT / "output" / "context_results_attachmentManateeZone.txt"
#CONTEXT_RESULTS_FILE = PROJECT_ROOT / "output" / "context_results_added_write_operation.txt"
CONTEXT_RESULTS_FILE = PROJECT_ROOT / "output" / "context_results_abort_batch.txt"
CONTEXT_EXTRACTION_BEFORE = 500
CONTEXT_EXTRACTION_AFTER = 500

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

def load_required_filters(path: Path) -> RequiredFilters:
    """
    Load field-specific required filters from a configuration file.

    Example:

        process=imagent
        library=MessagesCloudSync.framework
    """

    filters = RequiredFilters()

    with path.open("r", encoding="utf-8") as file:

        for line in file:

            line = line.strip()

            #
            # Skip blank lines and comments.
            #
            if not line or line.startswith("#"):
                continue

            field, value = line.split("=", 1)

            field = field.strip().lower()
            value = value.strip()

            if field == "process":
                filters.process = value

            elif field == "library":
                filters.library = value

            elif field == "subsystem":
                filters.subsystem = value

            else:
                raise ValueError(f"Unknown required filter: {field}")

    return filters