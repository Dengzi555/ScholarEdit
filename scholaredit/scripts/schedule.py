"""Plan explicitly simulated Word revision group times; no document I/O."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import math
import random




def parse_local(value):
    if "T" not in value and " " not in value:
        raise ValueError("include both date and time")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.microsecond:
        raise ValueError("use whole seconds")
    if dt.tzinfo is None:
        raise ValueError("include a UTC offset such as +08:00")
    return dt


def plan(windows, weights, seed=17):
    periods = []
    for pair in windows:
        start, end = map(parse_local, pair.split("/"))
        if end <= start or (periods and start < periods[-1][1]):
            raise ValueError("windows must be increasing, disjoint and in order")
        periods.append((start, end))
    weights = [float(w) for w in weights]
    if not periods or not weights or any(not math.isfinite(w) or w <= 0 for w in weights):
        raise ValueError("provide windows and finite positive weights")
    rng = random.Random(seed)
    # Allocate ordered groups by available time. Use every session when feasible.
    spans = [int((b-a).total_seconds()) for a, b in periods]
    n = len(weights)
    counts = [0] * len(spans)
    for i in range(n):
        if n >= len(spans) and i < len(spans):
            j = i
        else:
            j = max(range(len(spans)), key=lambda k: spans[k] / (counts[k]+1))
        counts[j] += 1
    result = []
    for (start, end), span, count in zip(periods, spans, counts):
        if not count:
            continue
        batch = weights[len(result):len(result)+count]
        gaps = [(1 + math.sqrt(w)) * rng.uniform(.65, 1.45) for w in batch]
        # Reading pauses within longer sessions.
        pos = rng.randint(4, 8)
        while pos < count and span >= 1800:
            gaps[pos] += rng.uniform(3, 7) * sum(gaps) / count
            pos += rng.randint(4, 8)
        total = sum(gaps) * (1 + rng.uniform(.25, .85) / count)
        elapsed = 0
        step = 1 if span >= count else 0
        for i, gap in enumerate(gaps):
            elapsed += gap
            seconds = (i + 1) * step + int((span - count * step) * elapsed / total)
            stamp = start + timedelta(seconds=seconds)
            result.append({"group": len(result)+1, "local": stamp.isoformat(),
                           "utc": stamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")})
    return {"simulated": True, "groups": result}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--window", action="append", required=True)
    cli.add_argument("--weights", nargs="+", type=float, required=True)
    cli.add_argument("--seed", type=int, default=17)
    args = cli.parse_args()
    try:
        print(json.dumps(plan(args.window, args.weights, args.seed)))
    except ValueError as exc:
        cli.error(str(exc))
