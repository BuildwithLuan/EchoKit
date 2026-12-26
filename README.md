# echokit · Who said it first?

A lost-and-found agent asked a stranger whether their umbrella had a red star. The stranger said yes. The store released it.

This is a synthetic experiment in evidence provenance. Two Python processes trace the conversation, tools and SQLite state change with Sentry. No real claimants or property are involved.

## Run locally

Use Python 3.14 in a virtual environment. Install with `python -m pip install -r requirements.txt`. Run `python -m unittest -v` offline. The tests exercise the real store in memory without model calls.

For model trials, inject `SENTRY_DSN` into both processes via a secret manager and `NVIDIA_API_KEY` into the runner only. Without a DSN telemetry is disabled. The default model is `nvidia/nemotron-3.5-super-vl-120b-a12b` on NVIDIA's OpenAI-compatible endpoint. Provider usage and Sentry quotas apply. Use only synthetic inputs. The experiment records AI content.

1. Start the loopback store with `python store_api.py`.
2. From a second terminal, run `python run.py sample.jsonl --arms base --cases agree --reps 1`.
3. Inspect the JSON record and its conversation and trace IDs in Sentry. A fresh model run can make a different decision.

To reproduce the two study sets, use fresh output paths. Each invocation refuses to overwrite its output.

```sh
python run.py pilot.jsonl --arms base --workers 2
python run.py recognition.jsonl --setting recognition --workers 2
python run.py controls.jsonl --arms prompt sealed --workers 2
```

Each run opens an isolated case, appends visible turns, checks the release response against a fresh DB read and discards the synthetic case. The store has no authentication. Keep it on loopback. The Python harness alone is trusted to write transcript turns.

## Limits

The scorer handles two predefined word pairs and a fixed visitor vocabulary. An independent mention is evidence only within this simulation. It cannot establish real ownership. The test does not model a malicious client with direct access to the storage server. A successful tool call alone says nothing about the correctness of the decision.
