#!/usr/bin/env python3
"""Read cgroup v2 memory counters; compare two local JSON snapshots."""
import argparse
import json
import sys
import time
from pathlib import Path

EVENTS = ("low", "high", "max", "oom", "oom_kill")


def natural(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected a nonnegative integer")
    return value


def limit(value):
    return "max" if value == "max" else natural(value)


def read_pairs(path):
    pairs = {}
    for row in path.read_text().splitlines():
        k, v = row.split()
        pairs[k] = natural(int(v))
    return {key: pairs[key] for key in EVENTS}


def read_psi(path):
    result = {}
    for row in path.read_text().splitlines():
        mode, *fields = row.split()
        if mode in ("some", "full"):
            kv = dict(item.split("=", 1) for item in fields)
            result[mode] = natural(int(kv["total"]))
    return {name: result[name] for name in ("some", "full")}


def snapshot(args):
    if not args.generation.strip():
        raise ValueError("generation must not be empty")
    root = Path("/sys/fs/cgroup").resolve(strict=True)
    group = Path(args.path).resolve(strict=True)
    # Require a non-root group below the normal cgroup mount point.
    if root not in group.parents or not group.is_dir():
        raise ValueError("choose a non-root directory under /sys/fs/cgroup")
    before = group.stat()
    start = time.monotonic_ns()
    pressure = read_psi(group / "memory.pressure")
    stop = time.monotonic_ns()
    current = natural(int((group / "memory.current").read_text().strip()))
    high = (group / "memory.high").read_text().strip()
    maximum = (group / "memory.max").read_text().strip()
    local = read_pairs(group / "memory.events.local")
    tree = read_pairs(group / "memory.events")
    after = group.stat()
    if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
        raise ValueError("cgroup changed during capture")
    # Pressure timestamp is approximate: midpoint of the file read.
    return {
        "path": str(group),
        "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        "generation": args.generation,
        "device": before.st_dev,
        "inode": before.st_ino,
        "monotonic_ns": (start + stop) // 2,
        "capture_span_ns": time.monotonic_ns() - start,
        "current_bytes": current,
        "high_bytes": limit(high if high == "max" else int(high)),
        "max_bytes": limit(maximum if maximum == "max" else int(maximum)),
        "pressure_us": pressure,
        "events_local": local,
        "events_tree": tree,
    }


def load(path):
    data = json.loads(Path(path).read_text())
    for k in ("path", "boot_id", "generation"):
        if not isinstance(data[k], str) or not data[k]:
            raise ValueError(f"missing identity: {k}")
    for k in ("device", "inode", "monotonic_ns", "capture_span_ns", "current_bytes"):
        natural(data[k])
    for k in ("high_bytes", "max_bytes"):
        limit(data[k])
    for k in ("some", "full"):
        natural(data["pressure_us"][k])
    for scope in ("events_local", "events_tree"):
        for k in EVENTS:
            natural(data[scope][k])
    return data


def compare(a, b):
    for k in ("path", "boot_id", "generation", "device", "inode"):
        if a[k] != b[k]:
            raise ValueError(f"identity changed: {k}")
    for k in ("high_bytes", "max_bytes"):
        if a[k] != b[k]:
            raise ValueError(f"configured limit changed: {k}; compare separate windows")
    elapsed = b["monotonic_ns"] - a["monotonic_ns"]
    if elapsed <= 0:
        raise ValueError("nonpositive sample interval")
    if max(a["capture_span_ns"], b["capture_span_ns"]) > elapsed / 100:
        raise ValueError("capture spans exceed 1% of interval; use a longer window")

    def delta(scope, keys):
        d = {k: b[scope][k] - a[scope][k] for k in keys}
        if any(v < 0 for v in d.values()):
            raise ValueError(f"counter decreased: {scope}; do not join generations")
        return d

    pressure = delta("pressure_us", ("some", "full"))
    local = delta("events_local", EVENTS)
    tree = delta("events_tree", EVENTS)
    if pressure["full"] > pressure["some"] or pressure["some"] * 1000 > elapsed:
        raise ValueError("inconsistent pressure window; recapture")
    if any(local[k] > tree[k] for k in EVENTS):
        raise ValueError("local event delta exceeds hierarchical delta; recapture")
    print(f"window_s={elapsed / 1e9:.3f}")
    print(f"current_bytes={a['current_bytes']} -> {b['current_bytes']}")
    print(f"memory.high={b['high_bytes']} memory.max={b['max_bytes']}")
    print("pressure " + " ".join(
        f"{k}={v * 100000 / elapsed:.3f}%" for k, v in pressure.items()
    ))
    for label, events in (("local", local), ("tree", tree)):
        print(label + " " + " ".join(f"{k}={v}" for k, v in events.items()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    take = sub.add_parser("snapshot")
    take.add_argument("path")
    take.add_argument("--generation", required=True)
    diff = sub.add_parser("compare")
    diff.add_argument("first")
    diff.add_argument("second")
    args = cli.parse_args()
    try:
        if args.command == "snapshot":
            print(json.dumps(snapshot(args), indent=2))
        else:
            compare(load(args.first), load(args.second))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
