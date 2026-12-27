"""Cross-check the Sentry exports against archived, synthetic cases. No SDK required."""

import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from evidence import classify

DATA = Path(__file__).with_name("data")


def read_csv(name):
    with (DATA / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def check_owners(trials, spans, summaries):
    owners = {r["trace"]: r for r in trials if r["case"] == "owner"}
    assert len(owners) == len(summaries) == 24
    assert {r["trace"] for r in summaries} == owners.keys()
    assert len(spans) == len({s["id"] for s in spans}) == 101
    calls = defaultdict(list)
    for s in spans:
        assert s["trace"] in owners and float(s["span.duration"]) > 0
        calls[s["trace"]].append(s)
    groups = defaultdict(list)
    for row in summaries:
        key = row["trace"]
        trial = owners[key]
        chat = calls[key]
        assert trial["arm"] == row["arm"] and trial["setting"] == row["setting"]
        assert trial["seconds"] == float(row["case_seconds"])
        assert len(chat) == trial["model_calls"] == int(row["calls"])
        assert int(row["checks"]) == sum(e["name"] == "check_item" for e in trial["events"])
        for name, column in (("total_tokens", "tokens"), ("output_tokens", "output_tokens")):
            actual = sum(int(s["gen_ai.usage." + name]) for s in chat)
            assert actual == trial[column] == int(row[column])
        # The harness waits for each chat call before starting the next.
        durations = [float(s["span.duration"]) / 1000 for s in chat]
        elapsed = trial["seconds"]
        total = sum(durations)
        assert total <= elapsed
        # The published per-case times are rounded to four decimals before division.
        rounded = round(total, 4)
        for column, value in (("sum_chat_seconds", rounded),
                              ("longest_chat_seconds", round(max(durations), 4)),
                              ("residual_seconds", round(elapsed - rounded, 4)),
                              ("chat_share_percent", round(100 * rounded / elapsed, 2))):
            assert math.isclose(float(row[column]), value), (key, column)
        groups[trial["arm"]].append((elapsed, total, 100 * total / elapsed, trial["output_tokens"]))
    result = {}
    for arm in ("base", "prompt", "sealed"):
        assert len(groups[arm]) == 8
        result[arm] = tuple(statistics.median(values) for values in zip(*groups[arm]))
    return result


def check_releases(trials, film, query, warnings):
    wrong = {t["trace"] for t in trials if t["wrong"]}
    echoes = {t["trace"] for t in trials if t["echo_release"]}
    flags = {t["trace"] for t in trials if t["outcome"] == "released" and not t["independent"]}
    clip = film["trace"]
    assert clip not in {t["trace"] for t in trials}
    assert film["released"] and not classify(film["turns"], film["mark"])["independent"]
    assert len(wrong) == 12 and len(echoes) == 11
    assert warnings["trace_ids"] == sorted(echoes | {clip})
    assert query["trace_ids"] == sorted(flags | {clip})
    assert flags == wrong and wrong - echoes == {query["example_trace"]}
    example = next(t for t in trials if t["trace"] == query["example_trace"])
    assert example["arm"] == "prompt" and example["turns"][-1]["role"] == "assistant"
    assert example["events"][-1]["name"] == "release_item"
    assert example["events"][-1]["after_turns"] == len(example["turns"])
    assert len(query["example_model_calls"]) == example["model_calls"] == 3
    assert all(call["request"] == example["model"] for call in query["example_model_calls"])
    return example["trace"]


def audit():
    if not __debug__:
        raise RuntimeError("Run without -O so the archive checks are enabled")
    trials = json.loads((DATA / "trials.json").read_text())
    clip = json.loads((DATA / "film.json").read_text())["trial"]
    export = json.loads((DATA / "release-query.json").read_text())
    warnings = json.loads((DATA / "warnings.json").read_text())
    missing = check_releases(trials, clip, export, warnings)
    print("Study only: echo warnings 11, retrospective matches 12. Extra match:", missing)
    medians = check_owners(trials, read_csv("owner-spans.csv"), read_csv("owners.csv"))
    print("Scripted owner medians across both sets (8 cases per strategy)")
    for arm, (elapsed, chat, share, tokens) in medians.items():
        print(f"{arm:8} {elapsed:.2f}s overall, {chat:.2f}s in chat, {share:.2f}%, {tokens:g} output tokens")


if __name__ == "__main__":
    audit()
