---
layout: script
title: "Log PBS node state transitions"
seo_title: "Log PBS node state transitions"
description: "PBS modifyvnode hook that records every vnode state change with old state, new state and comment as JSON lines, giving a history of node availability."
summary: "pbsnodes shows what state a node is in now, not when it went down or how often it flaps. This hook keeps a timeline of state changes that you can graph or search."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: audit-notify
category_title: "Accounting, audit and notifications"
kind_label: "PBS modifyvnode hook"
code_language: python
filename: "log-node-state-changes.py"
download: /assets/pbs-hooks/log-node-state-changes.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs node state history", "pbs modifyvnode hook", "pbs node flapping log", "pbs when did node go down"]
related:
  - { slug: audit-qmgr-changes, title: "Audit qmgr configuration changes on the PBS server" }
  - { slug: report-long-down-nodes, title: "Send a daily digest of PBS nodes that stay down" }
  - { slug: offline-node-on-failed-health-check, title: "Run a health script from PBS MoM and offline bad nodes" }
  - { slug: write-job-end-record, title: "Write a JSON record when each PBS job ends" }
  - { slug: reject-oversized-chunks, title: "Reject PBS chunks larger than any node" }
---
{% raw %}
## What it does

- Compares the vnode's previous and new state bits.
- Translates both to state names.
- Appends a JSON line with the node, both states and the current comment when they differ.

## The script

[Download log-node-state-changes.py](/assets/pbs-hooks/log-node-state-changes.py){: .download-link} 57 lines, Python 3.

```python
# log-node-state-changes.py - Log PBS node state transitions
#
# pbsnodes shows what state a node is in now, not when it went down or how
# often it flaps. This hook keeps a timeline of state changes that you can
# graph or search.
#
# Hook event: modifyvnode
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/node_states.jsonl'
# Skip changes that only involve job-busy, job-exclusive and resv-exclusive
# bits.
IGNORE_BUSY_TRANSITIONS = True
# ------------------------------------------------------------ END CONFIG


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def main(e):
    new, old = e.vnode, e.vnode_o
    before, after = int(old.state or 0), int(new.state or 0)
    if IGNORE_BUSY_TRANSITIONS:
        busy = (pbs.ND_STATE_JOBBUSY | pbs.ND_STATE_JOB_EXCLUSIVE |
                pbs.ND_STATE_RESV_EXCLUSIVE)
        before, after = before & ~busy, after & ~busy
    if before == after:
        e.accept()
    _append(LOG_FILE, {"ts": int(time.time()), "node": str(new.name),
                       "from": old.extract_state_strs(),
                       "to": new.extract_state_strs(),
                       "comment": str(new.comment or "")})
    e.accept()


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `/var/spool/pbs/site/node_states.jsonl` | File to append to, on the server host. |
| `IGNORE_BUSY_TRANSITIONS` | `True` | Skip changes that only involve job-busy, job-exclusive and resv-exclusive bits. |

## Install

```
qmgr -c "create hook log_node_state_changes"
qmgr -c "set hook log_node_state_changes event = modifyvnode"
qmgr -c "import hook log_node_state_changes application/x-python default log-node-state-changes.py"
qmgr -c "set hook log_node_state_changes enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The modifyvnode event is part of current OpenPBS and is not available in older PBS Professional releases.
- On large clusters during an outage this file grows quickly; rotate it.

{% endraw %}
