"""Guard the boundary between recorded live trials, video and post-study analysis."""
import json
import unittest
from pathlib import Path

from audit import DATA, check_owners, check_releases, read_csv


class ArchiveChecks(unittest.TestCase):
    def setUp(self):
        self.trials = json.loads((DATA / "trials.json").read_text())
        self.spans = read_csv("owner-spans.csv")
        self.owners = read_csv("owners.csv")
        self.clip = json.loads((DATA / "film.json").read_text())["trial"]
        self.query = json.loads((DATA / "release-query.json").read_text())
        self.warnings = json.loads((DATA / "warnings.json").read_text())

    def test_case_medians_and_embedded_viewer(self):
        metrics = check_owners(self.trials, self.spans, self.owners)
        self.assertEqual([round(metrics[a][0], 2) for a in ("base", "prompt", "sealed")],
                         [5.14, 5.81, 26.72])
        self.assertEqual(round(metrics["sealed"][2], 2), 99.58)
        self.assertEqual(metrics["sealed"][3], 1365)
        viewer = Path(__file__).with_name("index.html").read_text()
        encoded = viewer.split("const chatTimes = ", 1)[1].split(";", 1)[0]
        self.assertEqual(json.loads(encoded),
                         {r["trace"]: float(r["sum_chat_seconds"]) for r in self.owners})

    def test_different_denominator_caught(self):
        self.owners[0]["case_seconds"] = "100"
        with self.assertRaises(AssertionError):
            check_owners(self.trials, self.spans, self.owners)

    def test_duplicate_span_caught(self):
        self.spans[0] = self.spans[1]
        with self.assertRaises(AssertionError):
            check_owners(self.trials, self.spans, self.owners)

    def test_warning_and_search_have_one_different_case(self):
        missed = check_releases(self.trials, self.clip, self.query, self.warnings)
        self.assertEqual(missed, "08dd3db213ef4c1aab31a321b40b82c9")
        self.query["trace_ids"].remove(self.clip["trace"])
        with self.assertRaises(AssertionError):
            check_releases(self.trials, self.clip, self.query, self.warnings)
