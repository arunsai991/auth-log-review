# auth-log-review

A beginner-friendly defensive Python 3 command-line tool for summarizing a
local CSV of **synthetic** authentication events. It uses only Python's
standard library and is intended to help a person review aggregate counts.

## Input format

The CSV must have exactly these headers: `timestamp`, `user`, and `result`.
Headers may appear in any order. Each non-empty row must contain all three
values, an ISO 8601 timestamp, a non-empty user, and a result of `success` or
`failure` (case-insensitive). UTF-8 files with or without a byte-order mark are
accepted. Invalid headers or rows produce an error instead of a partial summary.

## Usage

From this directory, run:

```sh
python3 auth_log_review.py sample_auth_events.csv
```

Expected output:

```text
Authentication event summary
Events reviewed: 5
Successes: 2
Failures: 3
Users with 2 or more failures: 1
  jordan (2)
```

Users are listed alphabetically. A user is included in the repeated-failure
list when they have at least two failure events in the input file. This is a
human-review cue, not a judgment about the user's activity.

Run the unit tests with:

```sh
python3 -m unittest discover -s tests
```

## Limitations and safe use

- The included CSV contains invented names and timestamps. Use synthetic
  examples only; do not use real authentication logs or credentials.
- This tool reads one local CSV and prints aggregate counts. It does not access
  the network, scan systems, handle credentials, contact external services, or
  block users.
- Counts are not proof of malicious activity. The tool does not correlate
  events, account for context, or make security decisions; a human must review
  any follow-up.

This is an AI-assisted learning project. Review and understand the code before
using or adapting it.
