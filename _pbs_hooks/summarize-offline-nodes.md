---
layout: script
title: "Summarize offline and down PBS nodes with reasons"
seo_title: "Summarize offline and down PBS nodes with reasons"
description: "PBS admin utility in Python that reads pbsnodes JSON output and prints unavailable nodes grouped by comment, with how long each has been in that state."
summary: "pbsnodes -l lists unavailable nodes one per line with no sense of which share a cause. This tool groups them by comment so that forty nodes offlined for the same firmware issue read as one line."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: admin-utilities
category_title: "Admin utilities"
kind_label: "PBS admin utility"
code_language: python
filename: "summarize-offline-nodes.py"
download: /assets/pbs-hooks/summarize-offline-nodes.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbsnodes offline summary", "pbs list down nodes with comments", "pbsnodes json parse", "pbs node status report script"]
related:
  - { slug: pending-reasons-summary, title: "Summarize why PBS jobs are waiting" }
  - { slug: core-hours-by-account, title: "Report PBS core-hours by account from accounting logs" }
  - { slug: license-count-for-server-dyn-res, title: "Report free FlexLM licenses to the PBS scheduler" }
  - { slug: walltime-accuracy-by-user, title: "Report how well PBS users estimate walltime" }
  - { slug: check-infiniband-link, title: "Offline PBS nodes whose InfiniBand link is down" }
---
{% raw %}
## What it does

- Runs pbsnodes -a -F json, or reads the same JSON from a file given as argument.
- Keeps nodes whose state includes offline, down, stale or unknown.
- Prints one block per distinct comment with the node count, the longest time in state and the node names.

## The script

[Download summarize-offline-nodes.py](/assets/pbs-hooks/summarize-offline-nodes.py){: .download-link} 62 lines, Python 3.

```python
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
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `PBSNODES` | `/opt/pbs/bin/pbsnodes` | Path to pbsnodes. |
| `BAD_STATES` | `['offline', 'down', 'stale', 'state-unknown']` | State words that count as unavailable. |

## Install

```
cp summarize-offline-nodes.py /usr/local/sbin/pbs-offline-summary
chmod 755 /usr/local/sbin/pbs-offline-summary
pbs-offline-summary                 # live data from pbsnodes
pbs-offline-summary nodes.json      # or a saved "pbsnodes -a -F json" dump
```

## How it was checked

Not run against a live PBS server. python3 -m py_compile and 4 command-line cases with PBS commands or input files replaced by fixtures.

## Things to know

- JSON output from pbsnodes needs PBS Professional 14 or later, or OpenPBS.

{% endraw %}
