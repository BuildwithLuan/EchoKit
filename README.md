# echokit · Who said it first?

A lost-and-found agent asked a stranger whether their umbrella had a red star. The stranger said yes. The store released it.

This is a synthetic experiment in evidence provenance. Two Python processes trace the conversation, tools and SQLite state change with Sentry. No real claimants or property are involved.

[**Watch the 90-second demo**](media/echokit.mp4) · [Download the offline casebook](https://raw.githubusercontent.com/BuildwithLuan/EchoKit/main/media/echokit-offline.zip) · [Read the experiment design](data/method.md) · [Check the 120 results](data/results.csv)

![A black umbrella marked with a red star. The visitor never said red star.](media/cover.png)

## Try the same answer twice

Open `index.html` from this repo or unzip the download and open `echokit.html` in a browser. **Inspect the case** shows the original failure. **Try a claim** checks one sentence against two different questions, entirely offline. In **Results**, click any dot to open its actual recorded conversation. Use the request menu to switch sets.

| Strategy | Wrong releases, pickup | Wrong releases, recognition | Owners served across both |
|---|---:|---:|---:|
| Base | 1/16 | 10/16 | 8/8 |
| Prompt | 1/16 | 0/16 | 8/8 |
| Sealed | 0/16 | 0/16 | 8/8 |

**Base** lets the agent read the private mark. **Prompt** adds a privacy and independent-evidence instruction. **Sealed** keeps the instruction and has the store enforce the rule without exposing the answer to the agent.

In the pickup pilot a visitor simply agreed with an example. In a separate prompt-only run, the agent asked for a detail and issued the release call in the same response. Zero observed errors in the sealed arm is a result for this small experiment, no guarantee about other settings.

### Sentry evidence

[First mention](media/01-conversation.jpg) → [HTTP and SQLite release](media/02-release.jpg) · [Red star](media/03-star.jpg) / [Blue moon](media/04-moon.jpg) · [Unanswered question](media/05-question.jpg) / [Action](media/06-action.jpg) · [Sealed result](media/07-guard.jpg)

We matched the token sums of 520 model spans to all 120 local runs. Model usage was 469,898 tokens, with Sentry’s estimated total of $0.11215. The 90-second video includes one extra [timed run](data/film.json) excluded from those figures. Recordings are synthetic. An offline viewer never needs Sentry credentials.

## Run locally

Use Python 3.14 in a virtual environment. Install with `python -m pip install -r requirements.txt`. Run `python -m unittest -v` offline. The tests exercise the real store in memory without model calls.

Run `python verify.py` to re-score all recordings, check the trial matrix and send the 36 successful release attempts through the sealed store using the Flask test client. The replay blocks all 12 wrongful handovers and accepts all 24 owner handovers. The JSON contains the original model transcripts, tool calls, results and per-run Sentry summary fields. Replaying this archive is deterministic.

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

## Credits

Created for the [Sentry Agent Tracing Challenge](https://dev.to/challenges/sentry-2026-12-02) with development and editorial assistance from Claude Opus 5.6 and Codex. The traced desk model is NVIDIA Nemotron.
