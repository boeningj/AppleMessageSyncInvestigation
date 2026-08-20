"""
Apple Message Sync Investigation

Main entry point.

The Python Tutorial:  https://docs.python.org/3.13/tutorial/index.html
v3.13.14 Documentation:  https://docs.python.org/3.13/index.html

"""

from config import (
    CONTEXT_EXTRACTION_AFTER,
    CONTEXT_EXTRACTION_BEFORE,
    CONTEXT_RESULTS_FILE,
    EXCLUDE_TERMS_FILE,
    LOG_FILE,
    REQUIRED_FILTERS_FILE,
    SEARCH_RESULTS_FILE,
    SEARCH_TERMS_FILE,
    load_required_filters,
    load_terms,
)

from search_engine import SearchEngine


def print_banner() -> None:
    """Display the application banner."""

    print("=" * 60)
    print(" Apple Message Sync Investigation")
    print(" Version 0.5")
    print("=" * 60)
    print()


def main() -> None:

    print_banner()

    #
    # Load configuration
    #
    print("Loading search terms...")

    search_terms = load_terms(SEARCH_TERMS_FILE)
    exclude_terms = load_terms(EXCLUDE_TERMS_FILE)
    required_filters = load_required_filters(REQUIRED_FILTERS_FILE)

    print(f"Found {len(search_terms)} search terms.")
    print(f"Found {len(exclude_terms)} exclude terms.")

    configured_filters = sum(
        1
        for value in (
            required_filters.process,
            required_filters.library,
            required_filters.subsystem,
        )
        if value
    )

    print(f"Found {configured_filters} required filters.")
    print()

    #
    # Initialize search engine
    #
    search_engine = SearchEngine(LOG_FILE, SEARCH_RESULTS_FILE, CONTEXT_RESULTS_FILE, required_filters)

    print("Checking log file...")

    if not search_engine.validate_log_file():
        print("ERROR: Log file not found.")
        return

    file_size = search_engine.get_log_file_size()

    print("Log file found.")
    print(f"Log file size: {file_size:,} bytes")
    print()

    #
    # Analyze the log file schema (i.e. verify each JSONL record contains the expected fields).
    #
    #search_engine.analyze_schema()

    print()

    #
    # Search for interesting records
    #
    matches = search_engine.search(search_terms, exclude_terms)

    search_engine.extract_context(matches, before=CONTEXT_EXTRACTION_BEFORE, after=CONTEXT_EXTRACTION_AFTER,)


if __name__ == "__main__":
    main()