---
layout: script
title: "Offline PBS nodes whose InfiniBand link is down"
seo_title: "Offline PBS nodes whose InfiniBand link is down"
description: "PBS exechost_periodic hook that reads InfiniBand port state from sysfs, publishes an ib_ok resource and offlines nodes whose ports are not ACTIVE."
summary: "A node with a dead fabric port still runs serial jobs but hangs every MPI job that includes it. This hook checks the port state and takes the node out of the pool for multi-node work."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: health-load
category_title: "Node health and custom resources"
kind_label: "PBS exechost_periodic hook"
code_language: python
filename: "check-infiniband-link.py"
download: /assets/pbs-hooks/check-infiniband-link.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs infiniband link down", "pbs mpi job hangs bad node", "pbs ib port check hook", "pbs node fabric health"]
related:
  - { slug: offline-node-on-failed-health-check, title: "Run a health script from PBS MoM and offline bad nodes" }
  - { slug: check-filesystems-before-job, title: "Check required filesystems before a PBS job starts" }
  - { slug: check-clock-drift, title: "Offline PBS nodes whose clock has drifted" }
  - { slug: detect-load-without-jobs, title: "Flag PBS nodes that are busy but run no jobs" }
  - { slug: summarize-offline-nodes, title: "Summarize offline and down PBS nodes with reasons" }
---
{% raw %}
## What it does

- Reads the state file of every port matched by PORT_GLOB.
- Counts ports in the ACTIVE state and compares with MIN_ACTIVE_PORTS.
- Sets resources_available.ib_ok and, if OFFLINE is True, offlines the node when too few ports are active.

## The script

[Download check-infiniband-link.py](/assets/pbs-hooks/check-infiniband-link.py){: .download-link} 67 lines, Python 3.

```python
# check-infiniband-link.py - Offline PBS nodes whose InfiniBand link is down
#
# A node with a dead fabric port still runs serial jobs but hangs every MPI
# job that includes it. This hook checks the port state and takes the node out
# of the pool for multi-node work.
#
# Hook event: exechost_periodic
# Needs site-defined custom resource(s): ib_ok
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import glob
import pbs

# ---------------------------------------------------------------- CONFIG
# sysfs files holding the port state, for example '4: ACTIVE'.
PORT_GLOB = '/sys/class/infiniband/*/ports/*/state'
# Ports that must be ACTIVE.
MIN_ACTIVE_PORTS = 1
# Offline the node when the requirement is not met.
OFFLINE = True
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'ib: '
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
    if me not in e.vnode_list:
        e.accept()
    paths = glob.glob(PORT_GLOB)
    if not paths:
        e.accept()  # no InfiniBand hardware on this node
    active = 0
    for path in paths:
        try:
            with open(path) as fh:
                if "ACTIVE" in fh.read():
                    active += 1
        except (IOError, OSError):
            pass
    ok = active >= MIN_ACTIVE_PORTS
    e.vnode_list[me].resources_available["ib_ok"] = ok
    if not ok and OFFLINE:
        _offline(e, "%d of %d InfiniBand ports active" % (active, len(paths)))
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
| `PORT_GLOB` | `/sys/class/infiniband/*/ports/*/state` | sysfs files holding the port state, for example '4: ACTIVE'. |
| `MIN_ACTIVE_PORTS` | `1` | Ports that must be ACTIVE. |
| `OFFLINE` | `True` | Offline the node when the requirement is not met. |
| `COMMENT_PREFIX` | `ib: ` | Prefix of the vnode comment set when the node is offlined. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource ib_ok type=boolean,flag=h"
qmgr -c "create hook check_infiniband_link"
qmgr -c "set hook check_infiniband_link event = exechost_periodic"
qmgr -c "set hook check_infiniband_link freq = 300"
qmgr -c "import hook check_infiniband_link application/x-python default check-infiniband-link.py"
qmgr -c "set hook check_infiniband_link enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- An ACTIVE port can still have a degraded width or speed; check rate and symbol errors in your health script if that matters.

{% endraw %}
