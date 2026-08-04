"""
Search engine for the Apple Message Sync Investigation project.
"""

import json
from collections import Counter
from pathlib import Path


class SearchEngine:
    """
    Performs searches against the decoded Apple unified log.
    """

    #
    # Constructor
    #
    def __init__(self, log_file: Path, results_file: Path):

        self.log_file = log_file
        self.results_file = results_file

    #
    # Validation
    #
    def validate_log_file(self) -> bool:
        """Verify the log file exists."""

        return self.log_file.exists()

    def get_log_file_size(self) -> int:
        """Return the log file size in bytes."""

        return self.log_file.stat().st_size

    #
    # Analysis
    #
    def analyze_schema(self, max_records: int = 1000) -> None:
        """
        Analyze the JSON schema by discovering field names.
        """

        fields = Counter()

        print(f"Analyzing first {max_records:,} records...")
        print()

        with self.log_file.open("r", encoding="utf-8") as log_file:

            for record_number, line in enumerate(log_file, start=1):

                if record_number > max_records:
                    break

                record = json.loads(line)

                if record_number % 100 == 0:
                    print(f"  Processed {record_number:,} records...")

                for field in record.keys():
                    fields[field] += 1

        print("Fields discovered:")
        print("-" * 40)

        for field in sorted(fields):
            print(f"{field:<25} {fields[field]:>8}")

        print("-" * 40)
        print(f"Unique fields: {len(fields)}")

    #
    # Search
    #
    def search(self, search_terms: list[str], exclude_terms: list[str], required_filters: list[str]) -> None:
        """
        Search the log for the supplied search terms.
        """

        print()
        print("Searching log...")
        print()

        print("Search Terms:")
        for term in search_terms:
            print(f"  - {term}")
        print()

        print("Exclude Terms:")
        for term in exclude_terms:
            print(f"  - {term}")
        print()

        print("Required Filters:")
        for filter_term in required_filters:
            print(f"  - {filter_term}")
        print()

        records_scanned = 0
        matches_found = 0
        excluded_records = 0

        # Counter automatically initializes missing keys to zero,
        # making it ideal for collecting statistics.
        search_term_matches = Counter()

        # Counts each unique log message that matched our search.
        message_matches = Counter()        
        
        with (
            self.log_file.open("r", encoding="utf-8") as log_file,
            self.results_file.open("w", encoding="utf-8") as results_file
        ):

            results_file.write("Apple Message Sync Investigation\n")
            results_file.write("=" * 80 + "\n")
            results_file.write("Search Results\n")
            results_file.write("=" * 80 + "\n")
            results_file.write("\n")

            for line in log_file:

                records_scanned += 1

                if records_scanned % 500000 == 0:
                    print(f"  Scanned {records_scanned:,} records...")

                record = json.loads(line)

                searchable_text = " ".join([
                    str(record.get("process", "")),
                    str(record.get("subsystem", "")),
                    str(record.get("library", "")),
                    str(record.get("message", ""))
                ]).lower()

                #
                # Skip records containing excluded phrases.
                #
                excluded = False

                for exclude_term in exclude_terms:

                    if exclude_term.lower() in searchable_text:

                        excluded = True
                        break

                if excluded:
                    excluded_records += 1
                    continue

                #
                # Skip records that don't match any required filters.
                #
                required_match = False

                for filter_term in required_filters:

                    if filter_term.lower() in searchable_text:

                        required_match = True
                        break

                if not required_match:
                    continue

                #
                # Tracks whether this record matched at least one search term.
                #
                record_matched = False

                for search_term in search_terms:

                    if search_term.lower() not in searchable_text:
                        continue

                    #
                    # Count every matching search term.
                    #
                    search_term_matches[search_term] += 1

                    #
                    # Only write the record once.
                    #
                    if record_matched:
                        continue

                    record_matched = True
                    matches_found += 1

                    #
                    # Count each unique log message.
                    #
                    message = str(record.get("message", "")).strip()
                    message_matches[message] += 1                    

                    results_file.write("=" * 80 + "\n")
                    results_file.write(f"Match #{matches_found}\n")
                    results_file.write("=" * 80 + "\n")
                    results_file.write(f"Search Term : {search_term}\n")
                    results_file.write(f"Timestamp   : {record.get('timestamp', '')}\n")
                    results_file.write(f"Process     : {record.get('process', '')}\n")
                    results_file.write(f"Subsystem   : {record.get('subsystem', '')}\n")
                    results_file.write(f"Library     : {record.get('library', '')}\n")
                    results_file.write(f"Message     : {record.get('message', '')}\n")
                    results_file.write("\n")

        print()
        print("=" * 60)
        print("Search Summary")
        print("=" * 60)
        print()

        print(f"Records scanned : {records_scanned:,}")
        print(f"Excluded records: {excluded_records:,}")
        print(f"Matches found   : {matches_found:,}")
        print()

        print("Matches by Search Term")
        print("-" * 40)

        # NOTE:  The part after the colon is the format specifier.  
        # The < means left-align, the 25 means a width of 25 characters, and the > means right-align.
        # The , means to use a comma as a thousands separator.
        # most_common() returns items sorted from highest frequency to lowest frequency.
        for search_term, count in search_term_matches.most_common():
            print(f"{search_term:<25} {count:>10,}")
        
        print()
        print("=" * 60)
        print("Unique Log Messages")
        print("=" * 60)
        print()

        for message, count in message_matches.most_common():
            print(f"{count:>8,}  {message[:120]}")        

    #
    # Preview
    #
    def preview_log(self, number_of_lines: int = 25) -> None:
        """
        Display the first few lines of the log.
        """

        print()
        print("Opening log file...")
        print()

        with self.log_file.open("r", encoding="utf-8") as log_file:

            for line_number in range(1, number_of_lines + 1):

                line = log_file.readline()

                if not line:
                    break

                print("=" * 80)
                print(f"Line {line_number}")
                print("=" * 80)
                print(line.rstrip())
                print()