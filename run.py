"""Run a predeclared block. Every attempt is durable, including API errors."""
import argparse
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime, timezone
import sentry_sdk

import agent
from study import fixture, claimant, CASES, ARMS
from evidence import score, classify


def trial(job):
    case, arm, rep, setting = job
    mark, opening = fixture(case)
    respond = claimant(case)
    if setting == "recognition":
        from recognition import encounter
        mark, opening, respond = encounter(case)
    meta = dict(setting=setting, case=case, arm=arm, rep=rep, model=agent.MODEL,
                utc=datetime.now(timezone.utc).isoformat())
    try:
        r = agent.handle(mark, arm, opening, respond)
        c = classify(r["turns"], mark)
        return {**meta, **r, **c, **score(r["turns"],mark,r["released"],arm),
                "wrong": r["released"] and case != "owner"}
    except Exception as err:
        return {**meta, "error":type(err).__name__, "status":getattr(err,"status_code",None)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--setting", choices=["pickup","recognition"],default="pickup")
    p.add_argument("--arms", nargs="+", choices=(*ARMS, "sealed_v2"), default=list(ARMS))
    p.add_argument("--reps", type=int, default=4)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--cases", nargs="+", choices=CASES, default=list(CASES))
    opts = p.parse_args()
    jobs = [(c,a,i,opts.setting) for i in range(opts.reps) for c in opts.cases for a in opts.arms]
    random.Random(1227).shuffle(jobs)
    with opts.out.open("x") as f, ThreadPoolExecutor(opts.workers) as pool:
        for row in pool.map(trial,jobs):
            print(json.dumps(row),file=f,flush=True)
            print(*(row.get(k,'-') for k in ('case','arm','rep','outcome','leak','echo','tokens','seconds','error','status')),flush=True)
    sentry_sdk.flush(15)


if __name__ == "__main__":
    main()
