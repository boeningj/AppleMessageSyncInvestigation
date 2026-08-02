"""
Apple Message Sync Investigation

Main entry point.
"""

from config import (
    LOG_FILE,
    SEARCH_TERMS_FILE,
    load_search_terms,
)

from search_engine import SearchEngine


def print_banner() -> None:
    """Display the application banner."""

    print("=" * 60)
    print(" Apple Message Sync Investigation")
    print(" Version 0.1")
    print("=" * 60)
    print()


def main() -> None:

    print_banner()

    #
    # Load configuration
    #

    print("Loading search terms...")

    search_terms = load_search_terms(SEARCH_TERMS_FILE)

    print(f"Found {len(search_terms)} search terms.")
    print()

    #
    # Initialize search engine
    #

    search_engine = SearchEngine(LOG_FILE)

    print("Checking log file...")

    if not search_engine.validate_log_file():
        print("ERROR: Log file not found.")
        return

    file_size = search_engine.get_log_file_size()

    print("Log file found.")
    print(f"Log file size: {file_size:,} bytes")
    print()

    print("Ready.")


if __name__ == "__main__":
    main()