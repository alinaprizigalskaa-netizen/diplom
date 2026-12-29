"""Интервальный анализ сохранённых снимков одной базы и роли. Python 3.10+."""
import json
import math
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path


def ranks(values):
    n = len(values)
    if n < 2:
        return {}
    lower = 0
    result = {}
    for value, count in sorted(Counter(values.values()).items()):
        result[value] = F(2 * lower + count - 1, 2 * (n - 1))
        lower += count
    return {key: result[v] for key, v in values.items()}


def delta(a, b):
    if a is None or b is None:
        return "missing"
    if a[0] != b[0]:
        return "restart"
    calls = b[1] - a[1]
    ms = b[2] - a[2]
    if min(calls, ms) < 0:
        return "decrease"
    if not calls and ms:
        return "inconsistent"
    return calls, ms


def validate(frames, step=300):
    if len(frames) != 7:
        raise ValueError("seven snapshots required")
    for f in frames:
        if f["complete"] is not True:
            raise ValueError("incomplete")
        if any(not f[x] or f[x] != frames[0][x]
               for x in ("scope", "reset")):
            raise ValueError("scope or reset")
        if f["dealloc"] != frames[0]["dealloc"]:
            raise ValueError("eviction")
        for key, (epoch, calls, ms) in f["rows"].items():
            if (not key or not epoch or type(calls) is not int or
                type(ms) not in (int, float) or not math.isfinite(ms)
                or min(calls, ms) < 0):
                raise ValueError("invalid row")
    for a, b in zip(frames, frames[1:]):
        if abs((b["t"] - a["t"]) - step) > max(0.05 * step, 1):
            raise ValueError("interval")


def analyze(frames, weights=(5, 3, 2), threshold=5, *, step=300):
    if step not in (5, 300):
        raise ValueError("step")
    validate(frames, step)
    if (len(weights) != 3 or min(weights) < 0 or sum(weights) <= 0
            or not 0 < threshold <= 100):
        raise ValueError("settings")
    keys = sorted(set().union(*(f["rows"] for f in frames)))
    accepted, excluded = {}, {}
    observed = 0
    for key in keys:
        rows = [f["rows"].get(key) for f in frames]
        pairs = [delta(a, b) for a, b in zip(rows, rows[1:])]
        observed += sum(x[1] for x in pairs if isinstance(x, tuple))
        errors = [x for x in pairs if isinstance(x, str)]
        if errors:
            excluded[key] = errors[0]
        elif not sum(x[0] for x in pairs):
            excluded[key] = "idle"
        else:
            accepted[key] = pairs
    calls = {k: sum(x[0] for x in v) for k, v in accepted.items()}
    time = {k: sum(x[1] for x in v) for k, v in accepted.items()}
    mean = {k: F(str(time[k])) / calls[k] for k in time}
    totals = [sum(v[j][1] for v in accepted.values()) for j in range(6)]
    persistence = {}
    for k, pairs in accepted.items():
        hits = sum(t > 0 and 100 * x[1] >= threshold * t
                   for x, t in zip(pairs, totals))
        persistence[k] = F(hits, 6)
    rt, rm = ranks(time), ranks(mean)
    a, b, c = weights
    score = {k: (a * rt[k] + b * rm[k] + c * persistence[k])
             / sum(weights) for k in rt}
    order = sorted(time, key=lambda k: (-score.get(k, 0), -time[k], k))
    return dict(order=order, score=score, time=time, calls=calls, mean=mean,
                persistence=persistence, excluded=excluded,
                time_coverage=sum(time.values()) / observed if observed else None,
                key_coverage=len(time) / len(keys) if keys else None)


def sample(data):
    # синтетические приращения в секундах и вызовы за активный интервал
    rows = {k: ["start", 0, 0] for k in data}
    frames = []
    for j in range(7):
        frames.append(dict(t=j*300, scope="lab/db/role/top/v19", complete=True,
                           reset="start", dealloc=0,
                           rows={k: r.copy() for k, r in rows.items()}))
        if j < 6:
            for k, (seconds, count) in data.items():
                if seconds[j]:
                    rows[k][1] += count
                    rows[k][2] += seconds[j] * 1000
    return frames


small = dict(A=([10]*6, 1000), B=([9]*6, 9), C=([0]*5+[48], 12),
             D=([1]*6, 1000))
large = dict(**small, E=([7]*6, 14), F=([0,36,0,0,0,0], 360),
             G=([5]*6, 1), H=([4]*6, 8), I=([0,0,18,0,0,0], 1),
             J=([2]*6, 20), K=([1]*6, 1), L=([0,0,0,3,0,0], 3))


def study():
    frames = sample(large)
    result = analyze(frames)
    for k in result["order"]:
        print(k, *(float(result[x][k]) for x in
                   ("time", "calls", "mean", "persistence", "score")))
    for x in ("time", "mean", "calls"):
        print(x, sorted(large, key=lambda k:
              (-result[x][k], -result["time"][k], k))[:5])
    for t in (1, 5, 10, 15, 20):
        for w in ((5,3,2), (3,5,2), (5,3,0), (0,0,1)):
            print(t, w, "".join(analyze(frames, w, t)["order"][:5]))
    for t in (1, 5, 10):
        counts = Counter()
        for a in range(11):
            for b in range(11-a):
                order = analyze(frames, (a,b,10-a-b), t)["order"]
                counts.update(order[:5])
        print(t, counts)


if __name__ == "__main__":
    if sys.argv[1:] == ["--study"]:
        study()
    else:
        frames = (json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
                  if sys.argv[1:] else sample(small))
        print(json.dumps(analyze(frames), default=float, indent=2))

