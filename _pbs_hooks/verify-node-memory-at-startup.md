---
layout: script
title: "Offline PBS nodes that boot with missing memory"
seo_title: "Offline PBS nodes that boot with missing memory"
description: "PBS exechost_startup hook that compares MemTotal with the expected size for the node type when MoM starts and offlines nodes that lost a DIMM."
summary: "A node that trains out a bad DIMM at boot comes up looking healthy with less memory than its peers, and jobs sized for the node type then fail or swap. This hook catches the shortfall at MoM start."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: health-load
category_title: "Node health and custom resources"
kind_label: "PBS exechost_startup hook"
code_language: python
filename: "verify-node-memory-at-startup.py"
download: /assets/pbs-hooks/verify-node-memory-at-startup.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs node missing memory", "pbs dimm failure detect", "pbs exechost_startup offline", "pbs memtotal check"]
related:
  - { slug: check-memory-errors, title: "Offline PBS nodes with uncorrectable memory errors" }
  - { slug: publish-kernel-version, title: "Publish each PBS node's kernel version as a resource" }
  - { slug: detect-gpu-count-at-startup, title: "Set a PBS node's GPU count when MoM starts" }
  - { slug: flag-oom-killed-jobs, title: "Record when the kernel OOM killer hit a PBS job" }
  - { slug: summarize-offline-nodes, title: "Summarize offline and down PBS nodes with reasons" }
---
{% raw %}
## What it does

- Reads MemTotal from /proc/meminfo.
- Finds the expected size for this host from the first matching name pattern.
- Offlines the node if the total is more than TOLERANCE_PERCENT below the expected value.

## The script

[Download verify-node-memory-at-startup.py](/assets/pbs-hooks/verify-node-memory-at-startup.py){: .download-link} 64 lines, Python 3.

```python
# verify-node-memory-at-startup.py - Offline PBS nodes that boot with missing memory
#
# A node that trains out a bad DIMM at boot comes up looking healthy with less
# memory than its peers, and jobs sized for the node type then fail or swap.
# This hook catches the shortfall at MoM start.
#
# Hook event: exechost_startup
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Ordered list of [host name regex, expected memory in GB].
EXPECTED_GB = [['^gpu', 512], ['^himem', 1024], ['.*', 256]]
# Shortfall allowed for firmware and kernel reservations.
TOLERANCE_PERCENT = 5
# File to read MemTotal from.
MEMINFO = '/proc/meminfo'
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'memsize: '
# ------------------------------------------------------------ END CONFIG


def _offline(e, reason):
    """Mark this host's vnode offline with a comment the admins can grep."""
    me = pbs.get_local_nodename()
    if me in e.vnode_list:
        vn = e.vnode_list[me]
        vn.state = pbs.ND_OFFLINE
        vn.comment = "%s%s" % (COMMENT_PREFIX, reason)
    pbs.logmsg(pbs.LOG_WARNING, "%s: offlining %s: %s" % (e.hook_name, me, reason))


def main(e):
    me = pbs.get_local_nodename()
    total_gb = None
    try:
        with open(MEMINFO) as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    total_gb = int(line.split()[1]) / 1048576.0
    except (IOError, OSError, ValueError, IndexError):
        pass
    if total_gb is None:
        e.accept()
    for pattern, expected in EXPECTED_GB:
        if re.search(pattern, me):
            if total_gb < expected * (100 - TOLERANCE_PERCENT) / 100.0:
                _offline(e, "%.0f GB present, %d GB expected" % (total_gb, expected))
            break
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
| `EXPECTED_GB` | `[['^gpu', 512], ['^himem', 1024], ['.*', 256]]` | Ordered list of [host name regex, expected memory in GB]. |
| `TOLERANCE_PERCENT` | `5` | Shortfall allowed for firmware and kernel reservations. |
| `MEMINFO` | `/proc/meminfo` | File to read MemTotal from. |
| `COMMENT_PREFIX` | `memsize: ` | Prefix of the vnode comment set when the node is offlined. |

## Install

```
qmgr -c "create hook verify_node_memory_at_startup"
qmgr -c "set hook verify_node_memory_at_startup event = exechost_startup"
qmgr -c "import hook verify_node_memory_at_startup application/x-python default verify-node-memory-at-startup.py"
qmgr -c "set hook verify_node_memory_at_startup enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
