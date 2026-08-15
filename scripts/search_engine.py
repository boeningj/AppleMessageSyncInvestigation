"""
Search engine for the Apple Message Sync Investigation project.
"""

import json
from collections import Counter, deque
from pathlib import Path
from dataclasses import dataclass

@dataclass
class SearchMatch:
    """
    Represents a single matching record found during Pass 1.
    """

    record_number: int
    timestamp: str
    search_term: str
    message: str

@dataclass
class ActiveContext:
    """
    Represents a match currently being built during Pass 2.
    """

    match_number: int
    match: SearchMatch

    before_records: list[tuple[int, dict]]
    match_record: tuple[int, dict]
    after_records: list[tuple[int, dict]]

    after_remaining: int

@dataclass
class RequiredFilters:
    """
    Field-specific filters used to constrain log searches and context extraction.
    """

    process: str | None = None
    library: str | None = None
    subsystem: str | None = None

class SearchEngine:
    """
    Performs searches against the decoded Apple unified log.
    """

    def __init__(self, log_file: Path, results_file: Path, context_results_file: Path, required_filters: RequiredFilters):
        self.log_file = log_file
        self.results_file = results_file
        self.context_results_file = context_results_file
        self.required_filters = required_filters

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
    def search(self, search_terms: list[str], exclude_terms: list[str]) -> list[SearchMatch]:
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

        if self.required_filters.process:
            print(f"  Process   : {self.required_filters.process}")

        if self.required_filters.library:
            print(f"  Library   : {self.required_filters.library}")

        if self.required_filters.subsystem:
            print(f"  Subsystem : {self.required_filters.subsystem}")

        print()

        records_scanned = 0
        matches_found = 0
        excluded_records = 0

        # Counter automatically initializes missing keys to zero,
        # making it ideal for collecting statistics.
        search_term_matches = Counter()

        # Counts each unique log message that matched our search.
        message_matches = Counter()

        matches: list[SearchMatch] = []
        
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
                # Skip records that don't satisfy the configured field filters.
                #
                if not self.record_matches_required_filters(record):
                    continue

                #
                # Tracks whether this record matched at least one search term.
                #
                record_matched = False

                for search_term in search_terms:

                    #
                    # Skip records that don't contain the search term.
                    #
                    if search_term.lower() not in searchable_text:
                        continue

                    #
                    # Count every matching search term.
                    #
                    search_term_matches[search_term] += 1

                    #
                    # Only write the record once (i.e. don't write the same log record multiple times if it contains more than one search term).
                    #
                    if record_matched:
                        continue

                    record_matched = True
                    matches_found += 1

                    # ============================================================
                    # TEMPORARY DEBUG
                    # Dump the first matching JSON record exactly as it exists
                    # in system_logs.jsonl.
                    # ============================================================
                    #print()
                    #print("=" * 80)
                    #print("FULL JSON RECORD")
                    #print("=" * 80)
                    #print(json.dumps(record, indent=4, ensure_ascii=False))
                    #print()
                    #print("Stopping after first matching record.")
                    #return []

                    #
                    # Get the log message and timestamp.
                    #
                    message = str(record.get("message", "")).strip()
                    timestamp = str(record.get("timestamp", "")).strip()

                    #
                    # Save the match for Pass 2.
                    #
                    matches.append(SearchMatch(record_number=records_scanned, timestamp=timestamp, search_term=search_term, message=message))

                    #
                    # Count each unique log message.
                    #
                    message_matches[message] += 1                    

                    results_file.write("=" * 80 + "\n")
                    results_file.write(f"Match #{matches_found}\n")
                    results_file.write("=" * 80 + "\n")
                    results_file.write(f"Search Term : {search_term}\n")
                    results_file.write(f"Timestamp   : {timestamp}\n")
                    results_file.write(f"Process     : {record.get('process', '')}\n")
                    results_file.write(f"Subsystem   : {record.get('subsystem', '')}\n")
                    results_file.write(f"Library     : {record.get('library', '')}\n")
                    results_file.write(f"Message     : {message}\n")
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

        return matches

    #
    # Context Extraction
    #
    def extract_context(self, matches: list[SearchMatch], before: int = 25, after: int = 25 ) -> None:
        """
        Pass 2

        Extract surrounding context for each match found during Pass 1.
        """

        if not matches:
            print("No matches found.")
            return

        print()
        print("Extracting context...")
        print()

        print(f"Matches to process: {len(matches):,}")
        print()

        context_file = self.context_results_file

        with (
            self.log_file.open("r", encoding="utf-8") as log_file,
            context_file.open("w", encoding="utf-8") as output_file):

            output_file.write("Apple Message Sync Investigation\n")
            output_file.write("=" * 80 + "\n")
            output_file.write("Context Results\n")
            output_file.write("=" * 80 + "\n")
            output_file.write("\n")

            history = deque(maxlen=before)

            match_index = 0

            active_contexts: list[ActiveContext] = []

            for record_number, line in enumerate(log_file, start=1):

                #
                # Stop once we've created every context and all active
                # contexts have collected their AFTER records.
                #
                if match_index >= len(matches) and not active_contexts:
                    break

                record = json.loads(line)

                #
                # Add this record to every active context.
                #
                completed_contexts: list[ActiveContext] = []

                for context in active_contexts:

                    context.after_records.append((record_number, record))
                    context.after_remaining -= 1

                    #
                    # This context has collected all of its AFTER records.
                    # Save it so it can be written to the output file after
                    # we've finished processing this log record.
                    #
                    if context.after_remaining == 0:
                        completed_contexts.append(context)

                #
                # Write completed contexts and remove them from the active list.
                #
                for context in completed_contexts:

                    self.write_context(output_file, context)

                    active_contexts.remove(context)

                #
                # Is this the next match?
                #
                if (match_index < len(matches) and record_number == matches[match_index].record_number):

                    #
                    # OLD IMPLEMENTATION
                    #
                    # match = matches[match_index]
                    #
                    # if (match_index + 1) % 25 == 0:
                    #     print(f"  Processed {match_index + 1:,} of {len(matches):,} contexts...")
                    #
                    # self.write_match_header(output_file, match_index + 1, match)
                    #
                    # self.write_section_header(output_file, "BEFORE")
                    #
                    # for previous_record_number, previous_record in history:
                    #     self.write_record(output_file, previous_record_number, previous_record)
                    #
                    # self.write_section_header(output_file, "MATCH")
                    #
                    # self.write_record(output_file, record_number, record)
                    #
                    # self.write_section_header(output_file, "AFTER")
                    #
                    # after_remaining = after
                    #
                    # match_index += 1

                    match = matches[match_index]

                    #
                    # Report progress every 25 contexts.
                    #
                    if (match_index + 1) % 25 == 0:
                        print(
                            f"  Processed {match_index + 1:,} "
                            f"of {len(matches):,} contexts..."
                        )

                    #
                    # Create a new active context.
                    #
                    active_contexts.append(
                        ActiveContext(
                            match_number=match_index + 1,
                            match=match,
                            before_records=list(history),
                            match_record=(record_number, record),
                            after_records=[],
                            after_remaining=after,
                        )
                    )

                    match_index += 1

                history.append((record_number, record))

                if record_number % 500000 == 0:
                    print(f"  Context scan: {record_number:,} records...")

        print("Context extraction complete.")
        print(f"Output written to: {context_file}")
        print()

    #
    # Matches Required Filters
    #
    def record_matches_required_filters(self, record: dict) -> bool:
        """
        Returns True if the record satisfies all configured field filters.
        """

        if self.required_filters.process:

            process = str(record.get("process", "")).lower()

            if self.required_filters.process.lower() not in process:
                return False

        if self.required_filters.library:

            library = str(record.get("library", "")).lower()

            if self.required_filters.library.lower() not in library:
                return False

        if self.required_filters.subsystem:

            subsystem = str(record.get("subsystem", "")).lower()

            if self.required_filters.subsystem.lower() not in subsystem:
                return False

        return True

    #
    # Write Context
    #
    def write_context(self, output_file, context: ActiveContext) -> None:
        """
        Write a completed context to the output file.
        """

        #
        # Match Header
        #
        self.write_match_header(output_file, context.match_number, context.match)

        #
        # BEFORE
        #
        self.write_section_header(output_file, "BEFORE")

        #
        # Only write records matching our required filters.
        #
        for record_number, record in context.before_records:

            if self.record_matches_required_filters(record):
                self.write_record(output_file, record_number, record)

        #
        # MATCH
        #
        self.write_section_header(output_file, "MATCH")

        self.write_record(output_file, context.match_record[0], context.match_record[1])

        #
        # AFTER
        #
        self.write_section_header(output_file, "AFTER")

        #
        # Only write records matching our required filters.
        #
        for record_number, record in context.after_records:

            if self.record_matches_required_filters(record):
                self.write_record(output_file, record_number, record)

        output_file.write("=" * 80 + "\n\n")

    #
    # Write Record
    #
    def write_record(self, output_file, record_number: int, record: dict) -> None:
        """
        Write a single log record to the output file.
        """

        output_file.write(f"Record    : {record_number}\n")
        output_file.write(f"Timestamp : {record.get('timestamp', '')}\n")
        output_file.write(f"Process   : {record.get('process', '')}\n")
        output_file.write(f"Subsystem : {record.get('subsystem', '')}\n")
        output_file.write(f"Library   : {record.get('library', '')}\n")
        output_file.write(f"Message   : {record.get('message', '')}\n")
        output_file.write("\n")

    #
    # Write Match Header
    #
    def write_match_header(self, output_file, match_number: int, match: SearchMatch) -> None:
        """
        Write the header for a context match.
        """

        output_file.write("=" * 80 + "\n")
        output_file.write(f"Match #{match_number}\n")
        output_file.write("=" * 80 + "\n")
        output_file.write(f"Search Term : {match.search_term}\n")
        output_file.write(f"Timestamp   : {match.timestamp}\n")
        output_file.write(f"Record      : {match.record_number}\n")
        output_file.write(f"Matched Msg : {match.message}\n")
        output_file.write("\n")

    #
    # Write Section Header
    #
    def write_section_header(self, output_file, title: str) -> None:
        """
        Write a section header to the output file.
        """

        output_file.write("=" * 80 + "\n")
        output_file.write(f"{title}\n")
        output_file.write("=" * 80 + "\n\n")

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