"""Guard the boundary between recorded live trials, video and post-study analysis."""
import json
import unittest
import zipfile
from pathlib import Path

from audit import DATA, check_owners, check_releases, owner_rates, read_csv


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

    def test_owner_rates_and_comparison(self):
        rates = owner_rates(self.owners)
        self.assertEqual([round(rates[k], 1) for k in ("base", "prompt", "sealed")],
                         [51.8, 47.3, 55.2])
        times = {n: [float(t["case_seconds"]) for t in self.owners
                     if t["arm"] == "sealed" and t["checks"] == n] for n in ("1", "2")}
        self.assertEqual([len(times["1"]), len(times["2"])], [3, 5])
        self.assertGreater(min(times["1"]), max(times["2"]))
        self.assertEqual(max(times["1"]), 53.113)
        self.assertEqual(max(t["seconds"] for t in self.trials), 59.105)

    def test_casebook_and_offline_archive(self):
        viewer = (DATA.parent / "index.html").read_bytes()
        with zipfile.ZipFile(DATA.parent / "media/echokit-offline.zip") as bundle:
            self.assertEqual(bundle.namelist(), ["echokit.html"])
            self.assertEqual(bundle.read("echokit.html"), viewer)
        records = json.loads(viewer.decode().split("const DATA=", 1)[1].splitlines()[0][:-1])
        originals = {t["trace"]: t for t in self.trials}
        self.assertEqual(len(records), 120)
        self.assertEqual({t["trace"] for t in records}, originals.keys())
        for t in records:
            original = originals[t["trace"]]
            self.assertEqual(t["events"], original["events"])
            self.assertEqual(t["turns"], original["turns"])
            for e in t["events"]:
                self.assertIn(e["after_turns"], range(1, len(t["turns"]) + 1))

    def test_recognition_pair(self):
        for script, count in (("repeat", 4), ("swap", 3)):
            records = [t for t in self.trials if t["arm"] == "base"
                       and t["setting"] == "recognition" and t["case"] == script]
            self.assertEqual(len(records), 4)
            self.assertEqual(sum(t["echo_release"] for t in records), count)
