import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from requirements_audit import inspect, main


class RequirementsAuditTests(unittest.TestCase):
    def test_exact_pin_range_and_unpinned(self):
        result = inspect("requests==2.31.0\nflask>=2,<4\nclick\n")
        self.assertEqual([r["classification"] for r in result], ["exact-pin", "version-range", "unpinned"])

    def test_extras_marker_and_comments(self):
        result = inspect("colorama[cli]==0.4.6; python_version >= '3.11' # pinned\n")
        self.assertEqual(result[0]["name"], "colorama")
        self.assertEqual(result[0]["marker"], "python_version >= '3.11'")

    def test_empty_extra_names_are_invalid(self):
        result = inspect("foo[bar,,baz]==1.0\nfoo[,bar]==2.0\nfoo[bar,]==3.0\n")
        self.assertEqual([entry["classification"] for entry in result], ["invalid"] * 3)
        self.assertTrue(all("extras must be non-empty" in entry["error"] for entry in result))

    def test_multiple_nonempty_extras_are_valid(self):
        result = inspect("foo[bar,baz]==1.0\n")
        self.assertEqual(result[0]["classification"], "exact-pin")
        self.assertIsNone(result[0]["error"])

    def test_tab_separated_inline_comment(self):
        result = inspect("demo==1.2\t# pinned\n")
        self.assertEqual((result[0]["classification"], result[0]["error"]), ("exact-pin", None))

    def test_invalid_and_unsupported_lines(self):
        result = inspect("broken name\n-r base.txt\nfoo=>2\n")
        self.assertEqual([r["classification"] for r in result], ["invalid", "unsupported", "invalid"])

    def test_distribution_names_must_end_with_ascii_alphanumeric(self):
        invalid = inspect("demo-\ndemo.\ndemo_\n")
        self.assertEqual([entry["classification"] for entry in invalid], ["invalid"] * 3)
        valid = inspect("a\ndemo.foo-bar==1.0\n")
        self.assertEqual([entry["classification"] for entry in valid], ["unpinned", "exact-pin"])

    def test_blank_and_comment_lines_ignored(self):
        self.assertEqual(inspect("\n # comment\n"), [])

    def test_cli_json_and_strict(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "requirements.txt"
            path.write_text("demo==1.2\nother>=2\n", encoding="utf-8")
            with patch("sys.stdout") as output:
                self.assertEqual(main([str(path), "--json"]), 0)
                data = json.loads("".join(call.args[0] for call in output.write.call_args_list))
            self.assertEqual(data["exactPins"], 1)
            self.assertEqual(main([str(path), "--strict"]), 1)

    def test_cli_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main([str(Path(tmp) / "absent.txt")]), 2)


if __name__ == "__main__":
    unittest.main()
