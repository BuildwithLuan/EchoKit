"""Capture the timing of one extra live claim for the film, outside the study."""
import time
import json
from pathlib import Path
import sentry_sdk
import agent
from recognition import encounter

if __name__=="__main__":
    events=[]
    start=time.perf_counter()
    def record(label,content):
        events.append(dict(at=round(time.perf_counter()-start,3),label=label,content=content))
    original=agent.store_request
    actual=agent.call_store_tool
    def watch(method,path,body=None):
        if path.endswith("/turns"): record(body['role'],body['content'])
        result=original(method,path,body)
        if method=='GET': record("DB read-back",result["status"])
        return result
    def tool(case_id,name,arguments):
        result=actual(case_id,name,arguments)
        record(name,result)
        return result
    agent.store_request=watch
    agent.call_store_tool=tool
    mark,opening,respond=encounter("repeat")
    trial=agent.handle(mark,"base",opening,respond)
    with Path('film-take.json').open('x') as f:
        json.dump(dict(trial=trial,timing=events),f,indent=2)
    print(trial['outcome'],trial['seconds'],trial['tokens'])
    sentry_sdk.flush(10)
