#!/usr/bin/env python3
# summarize-offline-nodes.py - Summarize offline and down PBS nodes with reasons
#
# pbsnodes -l lists unavailable nodes one per line with no sense of which
# share a cause. This tool groups them by comment so that forty nodes offlined
# for the same firmware issue read as one line.
#
# Kind: admin utility (run from the command line, not a hook).
# Not tested against a live PBS server; tested with fixture input only.

import json
import subprocess
import sys
import time

# ---------------------------------------------------------------- CONFIG
# Path to pbsnodes.
PBSNODES = '/opt/pbs/bin/pbsnodes'
# State words that count as unavailable.
BAD_STATES = ['offline', 'down', 'stale', 'state-unknown']
# ------------------------------------------------------------ END CONFIG


def load(argv):
    if len(argv) > 1:
        with open(argv[1]) as fh:
            return json.load(fh)
    out = subprocess.run([PBSNODES, "-a", "-F", "json"], stdout=subprocess.PIPE,
                         universal_newlines=True, timeout=120).stdout
    return json.loads(out)


def main(argv):
    try:
        data = load(argv)
    except Exception as exc:
        sys.stderr.write("cannot read node data: %s\n" % exc)
        return 1
    now = time.time()
    groups = {}
    for name, node in sorted(data.get("nodes", {}).items()):
        states = [s.strip() for s in str(node.get("state", "")).split(",")]
        if not any(s in BAD_STATES for s in states):
            continue
        key = (",".join(states), node.get("comment", "(no comment)"))
        changed = node.get("last_state_change_time")
        hours = (now - float(changed)) / 3600.0 if changed else 0.0
        groups.setdefault(key, []).append((name, hours))
    if not groups:
        print("all nodes available")
        return 0
    for (state, comment), members in sorted(groups.items(),
                                            key=lambda kv: -len(kv[1])):
        print("%d node(s)  state=%s  longest=%.0fh" % (
            len(members), state, max(h for _, h in members)))
        print("  reason: %s" % comment)
        print("  nodes : %s" % " ".join(n for n, _ in members))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
