#!/usr/bin/env python3
"""Summarize synthetic authentication events for manual review."""

import argparse
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path
import sys


EXPECTED_HEADERS = {"timestamp", "user", "result"}
REPEATED_FAILURE_THRESHOLD = 2


class CSVValidationError(ValueError):
    """Raised when an input CSV does not match the expected event format."""


def summarize_csv(csv_path):
    """Return counts for a CSV containing timestamp, user, and result columns."""
    successes = 0
    failures = 0
    failures_by_user = Counter()

    with Path(csv_path).open(encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.reader(csv_file, strict=True)
        try:
            headers = next(reader, None)
            if headers is None:
                raise CSVValidationError("CSV file is empty; expected a header row.")
            if len(headers) != len(set(headers)) or set(headers) != EXPECTED_HEADERS:
                raise CSVValidationError(
                    "CSV headers must be exactly: timestamp, user, result."
                )
            columns = {name: index for index, name in enumerate(headers)}

            for row in reader:
                if not row:
                    continue
                line_number = reader.line_num
                if len(row) != len(headers):
                    raise CSVValidationError(
                        f"Row ending at line {line_number} has {len(row)} fields; "
                        f"expected {len(headers)}."
                    )

                timestamp = row[columns["timestamp"]].strip()
                user = row[columns["user"]].strip()
                result = row[columns["result"]].strip().lower()
                if not timestamp or not user:
                    raise CSVValidationError(
                        f"Row ending at line {line_number} has a blank timestamp or user."
                    )
                if not user.isprintable():
                    raise CSVValidationError(
                        f"Row ending at line {line_number} has a non-printable user value."
                    )
                try:
                    datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                except ValueError as error:
                    raise CSVValidationError(
                        f"Row ending at line {line_number} has an invalid ISO 8601 timestamp."
                    ) from error
                if result not in {"success", "failure"}:
                    raise CSVValidationError(
                        f"Row ending at line {line_number} has result "
                        "'success' or 'failure' expected."
                    )

                if result == "success":
                    successes += 1
                else:
                    failures += 1
                    failures_by_user[user] += 1
        except csv.Error as error:
            raise CSVValidationError(
                f"Invalid CSV data near line {reader.line_num}: {error}"
            ) from error

    repeated_failures = {
        user: count
        for user, count in sorted(failures_by_user.items())
        if count >= REPEATED_FAILURE_THRESHOLD
    }
    return {
        "events": successes + failures,
        "successes": successes,
        "failures": failures,
        "repeated_failures": repeated_failures,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Summarize a local CSV of synthetic authentication events."
    )
    parser.add_argument("csv_file", type=Path, help="path to the event CSV file")
    args = parser.parse_args(argv)

    try:
        summary = summarize_csv(args.csv_file)
    except (OSError, CSVValidationError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    print("Authentication event summary")
    print(f"Events reviewed: {summary['events']}")
    print(f"Successes: {summary['successes']}")
    print(f"Failures: {summary['failures']}")
    print(
        f"Users with {REPEATED_FAILURE_THRESHOLD} or more failures: "
        f"{len(summary['repeated_failures'])}"
    )
    for user, count in summary["repeated_failures"].items():
        print(f"  {user} ({count})")
    if not summary["repeated_failures"]:
        print("  None")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
