# Apple Message Sync Investigation

A Python-based forensic investigation into an iPhone's Messages in iCloud synchronization behavior, using Apple's Unified Logs and a local Messages database to determine why synchronization repeatedly paused and what was causing the underlying CloudKit failures.

## Objective

Investigate why Messages in iCloud synchronization repeatedly started, ran for several seconds, and then paused.

The investigation focuses on:

- Apple's Unified Logging system
- `imagent`
- `MessagesCloudSync.framework`
- CloudKit
- Messages in iCloud
- CloudKit synchronization operations
- Message and attachment synchronization
- `CKErrorDomain` failures
- Local Messages database state

The ultimate goal is to determine:

1. Why the synchronization session stops.
2. What CloudKit operation is failing.
3. What quota is being exceeded.
4. What data the failed operation is attempting to write.
5. Whether the synchronization failure explains the missing historical Messages data.

---

## Project Structure

```text
AppleMessageSyncInvestigation/
│
├── logs/
│   └── system_logs.jsonl
│
├── output/
│   └── investigation results
│
├── scripts/
│   ├── config.py
│   ├── main.py
│   ├── search_engine.py
│   └── split_results.py
│
├── sysdiagnose/
│   └── system_logs.logarchive/
│
├── tools/
│   └── unifiedlog_iterator-v0.6.0-x86_64-pc-windows-msvc/
│       ├── LICENSE
│       ├── README.md
│       └── unifiedlog_iterator.exe
│
├── .gitignore
├── exclude_terms.txt
├── README.md
├── required_filters.txt
├── search_terms.txt
├── search_terms_context_database.txt
└── search_terms_messages_sync.txt
```

### Key Directories

- **`scripts/`** — Python search and analysis engine.
- **`sysdiagnose/`** — Source Apple Unified Log archive used as investigation evidence.
- **`logs/`** — JSONL representation generated from the Unified Log archive.
- **`tools/`** — External log conversion utility.
- **`output/`** — Search results and extracted context reports.

---

## Generating an iPhone Sysdiagnose

The investigation begins with an iPhone sysdiagnose containing Apple's
Unified Logs.

A sysdiagnose should be captured while reproducing the problem being
investigated. For this investigation, the sysdiagnose was captured while
reproducing the Messages in iCloud synchronization failure.

### Generate the Sysdiagnose

On the iPhone:

1. Reproduce the problem being investigated and note the approximate time
   that the failure occurs.
2. **Press and hold all three buttons at the same time:** Volume Up,
   Volume Down, and the Side button. Continue holding all three buttons
   for a couple of seconds, then release them.
3. Wait several minutes for the sysdiagnose to be generated.

Apple's documentation describes this button combination as the method for
capturing a sysdiagnose on an iPhone.

### Locate the Sysdiagnose

After the sysdiagnose has been generated:

1. Open **Settings**.
2. Go to **Privacy & Security**.
3. Select **Analytics & Improvements**.
4. Select **Analytics Data**.
5. Locate the newly generated `sysdiagnose` entry.

The sysdiagnose can then be shared or transferred to a computer for analysis.

### Extract the Unified Log Archive

The sysdiagnose contains Apple's Unified Logs. The portion used by this
project is:

`system_logs.logarchive`

After transferring the sysdiagnose to a Windows workstation, the
`system_logs.logarchive` directory is placed under the project's
`sysdiagnose` directory:

```text
AppleMessageSyncInvestigation/
└── sysdiagnose/
    └── system_logs.logarchive/
```

The `system_logs.logarchive` directory is then converted to JSONL using
`unifiedlog_iterator.exe`.

The overall data pipeline is:

```text
iPhone
  │
  │ Reproduce problem
  │
  │ Generate sysdiagnose
  ▼
Sysdiagnose
  │
  └── system_logs.logarchive
          │
          │ unifiedlog_iterator.exe
          ▼
      system_logs.jsonl
          │
          ▼
AppleMessageSyncInvestigation
```

---

## Converting Apple's Unified Logs

Apple's Unified Logs are stored in a proprietary binary format inside the
`system_logs.logarchive` directory. The Python search engine does not read
this format directly.

The project uses the `unifiedlog_iterator` utility from Mandiant's
[macos-UnifiedLogs](https://github.com/mandiant/macos-UnifiedLogs) project
to convert the log archive into newline-delimited JSON (JSONL).

The version used for this investigation was **v0.6.0**, using the Windows
x86-64 build:

`unifiedlog_iterator-v0.6.0-x86_64-pc-windows-msvc.zip`

The release is available from the
[macos-UnifiedLogs v0.6.0 release page](https://github.com/mandiant/macos-UnifiedLogs/releases/tag/v0.6.0).

### Project Data Layout

The source `system_logs.logarchive` is stored under the project's
`sysdiagnose` directory:

```text
AppleMessageSyncInvestigation/
└── sysdiagnose/
    └── system_logs.logarchive/
```

The decoded JSONL output is stored under the project's `logs` directory:

```text
AppleMessageSyncInvestigation/
└── logs/
    └── system_logs.jsonl
```

### Conversion Tool

The Windows executable used by this project is:

`tools/unifiedlog_iterator-v0.6.0-x86_64-pc-windows-msvc/unifiedlog_iterator.exe`

The tool accepts a `logarchive` as input and produces the JSONL dataset used
by the Python investigation tools.

### Example

From the project directory:

```powershell
.\tools\unifiedlog_iterator-v0.6.0-x86_64-pc-windows-msvc\unifiedlog_iterator.exe --mode log-archive --input ".\sysdiagnose\system_logs.logarchive" --output ".\logs\system_logs.jsonl"
```

The resulting `logs/system_logs.jsonl` file is approximately 10.5 GB and
contains approximately 7.8 million log records.

The Python investigation tools operate on this JSONL file rather than
directly on Apple's proprietary binary Unified Log format.

---

## Investigation Approach

The project uses a two-pass analysis process against a decoded Apple Unified Log.

### Pass 1 — Search

The search engine scans the JSONL log and identifies records matching:

- Search terms
- Exclusion terms
- Required field filters

Required filters can be configured by field:

```text
process=imagent
library=MessagesCloudSync.framework
subsystem=MiCSync
```

Filters can be enabled or disabled independently.

Each matching record is saved as a `SearchMatch` for further analysis.

### Pass 2 — Context Extraction

The second pass re-scans the log and extracts records surrounding each match.

This allows the investigation to reconstruct the sequence of events before and after significant synchronization events rather than examining individual log messages in isolation.

For example:

```text
Preparing sync statistics
        ↓
Starting write
        ↓
Added write operation
        ↓
Quota Exceeded
        ↓
Aborting after finishing batch
        ↓
CKModifyRecordsOperation
        ↓
syncJob failed
        ↓
Sync deactivated
```

The number of records captured before and after a match is configurable.

---

## Search Engine

The investigation tool is implemented in Python.

### Major Components

#### `scripts/search_engine.py`

Provides:

- JSONL log scanning
- Search-term matching
- Exclusion filtering
- Field-specific required filters
- Match tracking
- Context extraction
- Context report generation

The search engine uses dataclasses including:

- `SearchMatch`
- `ActiveContext`
- `RequiredFilters`

#### `scripts/config.py`

Provides:

- Project path configuration
- Search-term loading
- Exclusion-term loading
- Required-filter loading
- Output-file configuration
- Context extraction configuration

The number of log records included before and after each search match is
configured using:

```python
CONTEXT_EXTRACTION_BEFORE = 500
CONTEXT_EXTRACTION_AFTER = 500
```

These values control how many Unified Log records are included before and
after each matching record during Pass 2 context extraction.

### Investigation Profiles

The project supports both broad searches and focused forensic investigations.

The active search-term file and context-results file are selected in `scripts/config.py`.

A broad search can use:

```text
search_terms.txt
```

This file contains multiple terms used for broader exploration of Unified Log activity.

Focused investigations use topic-specific search-term and context-results
files. Each focused investigation can use its own search-term file and
context-results file:

```text
search_terms_<topic>.txt
context_results_<topic>.txt
```

The search-term file defines the specific log messages or terms being
investigated. Pass 1 identifies matching records, and Pass 2 extracts
surrounding log context into the configured context-results file.

Only one search-term file and one context-results file are active at a time.
The active investigation is selected by configuring `SEARCH_TERMS_FILE` and
`CONTEXT_RESULTS_FILE` in `scripts/config.py`.

#### `scripts/main.py`

Application entry point that:

1. Loads configuration.
2. Displays the configured investigation parameters.
3. Validates the log file.
4. Performs Pass 1 searching.
5. Performs Pass 2 context extraction.

#### `scripts/split_results.py`

Utility for splitting a large search-results file into two smaller files
while preserving complete search matches.

The utility splits the results at a specified match number rather than
splitting by line count or file size.

---

## Evidence

The investigation was based on data recovered from an iPhone, including:

- `sms.db`
- `system_logs.logarchive`
- Decoded Unified Log JSONL

The original decoded Unified Log dataset is approximately **10.5 GB** and contains approximately **7.8 million JSONL records**.

The original Apple Unified Log archive was decoded using Mandiant's open-source `macos-UnifiedLogs` project.

The parser provides information including:

- Process ID
- Thread ID
- Activity ID
- Parent Activity ID
- Timestamp
- Process
- Library
- Subsystem
- Category
- Event type
- Log type
- Raw message
- Message entries
- Reconstructed log message
- UUID information
- Evidence/source tracev3 file

The investigation confirmed that the parser preserves the `<private>` values present in Apple's Unified Log output rather than introducing additional redaction.

---

## Significant Findings

### CloudKit Is Directly Involved in the Failure

The synchronization process repeatedly produced records containing:

```text
Process: imagent
Library: MessagesCloudSync.framework
```

and attempted operations against:

```text
ContainerID=com.apple.messages.cloud
```

The failures contained:

```text
Error Domain=CKErrorDomain
Code=25
```

with:

```text
CKRetryAfter=...
```

---

### Attachment Write Operations Were Failing

The logs identified a CloudKit operation group:

```text
Sync-UserInitiated-Attachment-write
```

and a CloudKit operation:

```text
CKModifyRecordsOperation
```

against the Messages CloudKit container.

The synchronization logs also identified:

```text
attachmentManateeZone
```

as the zone involved in the failed attachment write.

---

### Entire Write Batches Were Being Rejected

The investigation found repeated sequences in which approximately 200 records failed:

```text
Record <private> failed to write because Quota Exceeded
```

followed by:

```text
0 records attachmentManateeZone written, 200 failures
```

and:

```text
Aborting after finishing batch due to:
Error Domain=CKErrorDomain Code=25
```

The same general failure sequence occurred repeatedly.

Six occurrences of:

```text
Aborting after finishing batch
```

were identified in the analyzed log.

---

### CloudKit Operation Completion Followed the Failure

The extracted context showed a CloudKit operation immediately associated with the failed batch:

```text
CKModifyRecordsOperation
operationGroup=Sync-UserInitiated-Attachment-write
container=com.apple.messages.cloud
```

The subsequent synchronization sequence included failure and deactivation of the sync job.

This established that the failure was not merely a generic Messages error; the Messages synchronization subsystem was reaching a CloudKit record-write operation and receiving a quota-related failure.

---

## Storage Investigation

The investigation was also correlated with the physical storage state of the iPhone and iCloud.

Initially:

- Messages on iPhone: approximately **11.8 GB**
- Messages stored in iCloud: approximately **3.6–3.8 GB**
- Free iCloud storage: approximately **1.2 GB**
- iCloud plan: **5 GB**

During the investigation, a large number of message attachments were manually deleted.

Video attachment storage on the iPhone was reduced from approximately:

```text
26.13 GB
```

to:

```text
95.4 MB
```

Messages storage on the iPhone subsequently decreased to approximately:

```text
1.94 GB
```

During this cleanup, Messages in iCloud temporarily increased to approximately:

```text
4.8 GB
```

before eventually decreasing to:

```text
3.33 GB
```

with approximately:

```text
47,702 messages
```

reported in iCloud.

The Messages synchronization status eventually changed to:

```text
Synced today
```

This strongly supports a relationship between the attachment cleanup, available iCloud storage, and the previously observed CloudKit quota failures.

However, the investigation has **not yet conclusively established the precise quota mechanism represented by `CKErrorDomain Code=25`**.

---

## Important Unresolved Questions

The investigation is ongoing.

The following questions remain open.

### What Exactly Is an "Attachment"?

The logs identify:

```text
attachmentManateeZone
```

and:

```text
Sync-UserInitiated-Attachment-write
```

but Apple's public logging does not expose the individual record identifiers.

The records appear as:

```text
Record <private>
```

Therefore, the investigation has not yet established exactly which individual records were being written.

---

### What Specific Quota Was Exceeded?

The logs clearly report:

```text
CKErrorDomain Code=25
```

and:

```text
Quota Exceeded
```

However, the logs do not identify whether this represents:

- Overall iCloud storage capacity
- A CloudKit container quota
- A zone-specific quota
- A record or operation limit
- Another server-side quota

The observed storage behavior makes insufficient iCloud storage a strong hypothesis, but this remains an area for further investigation.

---

### Does the Quota Failure Explain the Missing Historical Messages?

The iPhone currently has a persistent gap in the visible Messages history from approximately late 2018 through early 2023.

After the attachment cleanup, Messages in iCloud eventually reported that synchronization had completed.

However, the historical gap remained.

Therefore, the investigation currently treats these as potentially related but **not yet proven to be the same problem**.

A new post-sync iPhone backup is being created so that the current local `sms.db` can be compared with an earlier backup.

---

## Next Investigation Step

The next phase is to compare the local Messages database before and after the successful synchronization.

The comparison will examine:

- Total message count
- Earliest message date
- Latest message date
- Message counts by year
- The 2018–2023 historical gap
- Attachment records
- Other relevant database statistics

This will help determine whether the successful synchronization actually changed the local Messages database and whether the iCloud message count corresponds closely to the local database.

---

## Project Status

**Version 0.5**

Current status:

- [x] Python investigation environment created
- [x] Apple Unified Logs decoded
- [x] 10.5 GB JSONL dataset analyzed
- [x] Search engine implemented
- [x] Configurable search terms implemented
- [x] Exclusion terms implemented
- [x] Field-specific required filters implemented
- [x] Two-pass context extraction implemented
- [x] CloudKit quota failure identified
- [x] `CKModifyRecordsOperation` identified
- [x] `attachmentManateeZone` identified
- [x] Repeated failed attachment-write batches identified
- [x] Attachment cleanup experiment performed
- [x] Messages synchronization subsequently reported as completed
- [ ] Compare pre-sync and post-sync `sms.db`
- [ ] Determine whether missing historical messages exist in iCloud
- [ ] Determine precisely what CloudKit quota is being exceeded
- [ ] Determine the specific records represented by the failed attachment writes

---

## Why This Project Matters

This project demonstrates a practical forensic debugging workflow rather than a synthetic programming exercise.

The investigation combines:

- Python
- JSONL processing
- Large-file streaming
- Dataclasses
- Structured filtering
- Multi-pass analysis
- Log correlation
- SQLite database analysis
- Apple's Unified Logging format
- CloudKit error analysis
- Experimental validation

The search engine was designed to process a **10+ GB log dataset without loading the entire file into memory**, while retaining enough information to reconstruct the context surrounding individual synchronization failures.

The project is an example of using software engineering techniques to investigate a complex system where the underlying implementation is largely undocumented and controlled by a third party.