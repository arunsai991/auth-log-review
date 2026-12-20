import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from auth_log_review import CSVValidationError, main, summarize_csv


class SummarizeCSVTests(unittest.TestCase):
    def write_csv(self, content):
        temporary_file = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", delete=False
        )
        self.addCleanup(Path(temporary_file.name).unlink, missing_ok=True)
        with temporary_file:
            temporary_file.write(content)
        return Path(temporary_file.name)

    def test_summarizes_counts_and_repeated_failures(self):
        csv_path = Path(__file__).parents[1] / "sample_auth_events.csv"

        self.assertEqual(
            summarize_csv(csv_path),
            {
                "events": 5,
                "successes": 2,
                "failures": 3,
                "repeated_failures": {"jordan": 2},
            },
        )

    def test_accepts_reordered_headers_and_case_insensitive_results(self):
        csv_path = self.write_csv(
            "result,user,timestamp\nSUCCESS,alex,2025-01-15T09:00:00Z\n"
        )

        self.assertEqual(
            summarize_csv(csv_path),
            {
                "events": 1,
                "successes": 1,
                "failures": 0,
                "repeated_failures": {},
            },
        )

    def test_rejects_missing_or_duplicate_headers(self):
        for headers in ("timestamp,user\n", "timestamp,user,result,result\n"):
            with self.subTest(headers=headers):
                with self.assertRaisesRegex(CSVValidationError, "headers"):
                    summarize_csv(self.write_csv(headers))

    def test_rejects_malformed_rows_and_values(self):
        cases = (
            ("timestamp,user,result\n2025-01-15T09:00:00Z,alex\n", "fields"),
            ("timestamp,user,result\nnot-a-time,alex,success\n", "timestamp"),
            ("timestamp,user,result\n2025-01-15T09:00:00Z,,success\n", "blank"),
            (
                'timestamp,user,result\n2025-01-15T09:00:00Z,"alex\x1b",failure\n',
                "non-printable",
            ),
            (
                "timestamp,user,result\n2025-01-15T09:00:00Z,alex,unknown\n",
                "result",
            ),
        )
        for content, expected_error in cases:
            with self.subTest(expected_error=expected_error):
                with self.assertRaisesRegex(CSVValidationError, expected_error):
                    summarize_csv(self.write_csv(content))

    def test_cli_reports_validation_errors(self):
        csv_path = self.write_csv("timestamp,user\n")
        stdout = io.StringIO()
        stderr = io.StringIO()

        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exit_code = main([str(csv_path)])

        self.assertEqual(exit_code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("Error:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
