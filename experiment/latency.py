"""Sequential in-process ASGI benchmark with a disposable bank and unique payment keys."""
import json
import platform
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from fastapi.testclient import TestClient
from bank.application import create_app
from demo import setup, events

def run():
    with TemporaryDirectory() as home, TestClient(create_app(home)) as client:
        owner=Path(home,'owner.token').read_text()
        auth,grant=setup(client,owner)
        elapsed=[];core=[];explained=0
        for i in range(510):
            body=events(grant,1000+i)
            start=time.perf_counter_ns()
            response=client.post('/api/score',headers=auth,json=body)
            wall=(time.perf_counter_ns()-start)/1e6
            row=response.raise_for_status().json()
            if i>=10:
                elapsed.append(wall);core.append(row['latency_ms']);explained+=bool(row['reasons'])
        def summary(x):return dict(zip(['p50_ms','p95_ms'],np.percentile(x,[50,95]).tolist()))
        result=dict(samples=len(core),warmup=10,concurrency=1,hardware=platform.machine(),system=platform.system(),
                    python=sys.version.split()[0],core=summary(core),asgi_client=summary(elapsed),reason_coverage=explained/len(core))
        Path('evidence/latency.json').write_text(json.dumps(result,indent=2)+'\n')
        print(result)
if __name__=='__main__':run()
