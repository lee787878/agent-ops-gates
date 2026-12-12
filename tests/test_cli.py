import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from agent_ops_gates.cli import main


class CliTests(unittest.TestCase):
    def test_stdin_json_output_and_exit_code(self) -> None:
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO("- 待核对\n")), redirect_stdout(output):
            exit_code = main(["--format", "json"])

        self.assertEqual(exit_code, 1)
        report = json.loads(output.getvalue())
        self.assertFalse(report[0]["ok"])
        self.assertEqual(
            [item["rule"] for item in report[0]["findings"]],
            ["markdown-list-marker", "internal-term"],
        )

    def test_clean_stdin_returns_zero(self) -> None:
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO("这是一条干净的正文。\n")), redirect_stdout(output):
            exit_code = main([])

        self.assertEqual(exit_code, 0)
        self.assertIn("OK", output.getvalue())


if __name__ == "__main__":
    unittest.main()
