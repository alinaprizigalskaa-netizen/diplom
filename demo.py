import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from reference.ranking import analyze

if sys.argv[1:] not in ([], ["--full"]):
    raise SystemExit("demo.py [--full]")
step = 300 if "--full" in sys.argv else 5
password = next(x.split("=", 1)[1] for x in Path(".env").read_text().splitlines()
                if x.startswith("LAB_READER="))
out = Path("artifacts") / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
out.mkdir(parents=True)
sql = Path("lab/workload.sql").read_bytes()
frames = []
for i in range(7):
    # первый запуск создаёт записи до начала измерений
    subprocess.run(["docker", "compose", "exec", "-T", "db", "psql", "-X",
                    "-U", "postgres", "-d", "qp_lab", "-v", "ON_ERROR_STOP=1"],
                   input=sql, stdout=subprocess.DEVNULL, check=True)
    if not i:
        start = time.monotonic()
    time.sleep(max(0, start + step*i - time.monotonic()))
    data = subprocess.check_output(
        ["dotnet", "Collector/bin/Debug/net10.0/Collector.dll"],
        env=dict(os.environ, LAB_READER=password))
    frames.append(json.loads(data))
    print(i+1, "groups:", len(frames[-1]["rows"]), flush=True)
    (out/"frames.json").write_text(json.dumps(frames, indent=2))
r = analyze(frames, step=step)
assert len(r["order"]) == 8 and all(n == 6 for n in r["calls"].values())
result = dict(step_seconds=step, **r)
(out/"result.json").write_text(json.dumps(result, default=float, indent=2))
print(out)
for key in r["order"]:
    print(key, r["calls"][key], round(r["time"][key],3), round(float(r["score"][key]),4))
