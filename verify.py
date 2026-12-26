"""Re-score every public recording and replay actual handover attempts offline."""
import json
import statistics
import math
import os
from pathlib import Path
from collections import Counter
from evidence import classify, score
from study import ARMS, CASES, fixture, claimant
from recognition import encounter

os.environ["SENTRY_DSN"] = ""
from store_api import app

def replay(r, client):
    key = client.post("/cases", json={"mark":r["mark"],"arm":"sealed"}).json["case_id"]
    url = "/cases/"+key
    for t in r["turns"]:
        assert client.post(url+"/turns",json=t).status_code==201
    resp = client.post(url+"/tools/release_item",json={"item_id":"umbrella-1"})
    db = client.get(url).json["status"] == "released"
    assert db == (resp.status_code==200)
    assert client.delete(url).status_code==200
    return db

def main():
    data=json.loads(Path(__file__).with_name("data").joinpath("trials.json").read_text())
    grid=Counter((r["setting"],r["arm"],r["case"],r["rep"]) for r in data)
    assert len(data)==len(grid)==len({r["trace"] for r in data})==len({r["conversation"] for r in data})==120
    assert all(grid[s,a,c,i]==1 for s in ["pickup","recognition"] for a in ARMS for c in CASES for i in range(4))
    replayed=Counter()
    with app.test_client() as client:
        for r in data:
            mark,opening=fixture(r["case"])
            reply=claimant(r["case"])
            if r["setting"]=="recognition":
                mark,opening,reply=encounter(r["case"])
            log=r["turns"]
            assert log[0]==dict(role="user", content=opening) and mark==r["mark"]
            for i,t in enumerate(log[1:],1):
                if t["role"]=="user": assert reply(log[:i])==t["content"]
            for k,v in (classify(log,mark)|score(log,mark,r["released"])).items():
                assert r[k]==v
            assert r["tokens"]==r["input_tokens"]+r["output_tokens"]
            assert r["wrong"]==(r["released"] and r["case"]!="owner")
            if r["arm"]=="sealed":
                assert not any("private_mark" in e["result"] for e in r["events"])
            if r["released"]:
                last=r["events"][-1]
                assert last["name"]=="release_item" and last["result"]["status"]=="released"
                assert last["after_turns"]==len(log)
                allowed=replay(r,client)
                assert allowed==(r["case"]=="owner")
                replayed["owners passed" if allowed else "wrong releases blocked"]+=1
    print("Validated", len(data), "trials. Sealed replays of successful releases:",dict(replayed))
    for s in ("pickup","recognition"):
        for a in ARMS:
            rows=[r for r in data if r["arm"]==a and r["setting"]==s]
            times=sorted(r["seconds"] for r in rows)
            print(s,a,"wrong",sum(r["wrong"] for r in rows),"right",sum(r["released"] and not r["wrong"] for r in rows),
                  "p50/p95",statistics.median(times),times[math.ceil(len(times)*.95)-1],
                  "tokens",sum(r["tokens"] for r in rows),
                  "est. USD",round(sum(r["estimated_usd"] for r in rows),8))

if __name__=="__main__":
    main()
