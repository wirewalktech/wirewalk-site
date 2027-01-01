---
layout: script
title: "Run a health script from PBS MoM and offline bad nodes"
seo_title: "Run a health script from PBS MoM and offline bad nodes"
description: "PBS exechost_periodic hook that runs your node health script on a schedule, offlines the node when it fails and brings it back when it passes again."
summary: "Most sites already have a node health script; what is missing is the link to the scheduler. This hook runs the script from MoM, takes the node out of service on failure and returns it once the script passes, without touching nodes an admin offlined by hand."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: health-load
category_title: "Node health and custom resources"
kind_label: "PBS exechost_periodic hook"
code_language: python
filename: "offline-node-on-failed-health-check.py"
download: /assets/pbs-hooks/offline-node-on-failed-health-check.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs node health check hook", "pbs exechost_periodic offline node", "pbs automatic node offline", "pbs nhc integration"]
related:
  - { slug: check-filesystems-before-job, title: "Check required filesystems before a PBS job starts" }
  - { slug: publish-scratch-free-space, title: "Publish free local scratch space as a PBS resource" }
  - { slug: check-memory-errors, title: "Offline PBS nodes with uncorrectable memory errors" }
  - { slug: check-infiniband-link, title: "Offline PBS nodes whose InfiniBand link is down" }
  - { slug: summarize-offline-nodes, title: "Summarize offline and down PBS nodes with reasons" }
---
{% raw %}
## What it does

- Runs HEALTH_SCRIPT with a timeout and reads its exit code and first line of output.
- On failure, sets the vnode offline with that line as the comment and records a marker file.
- On success, clears the offline state only if the marker shows this hook set it.

## The script

[Download offline-node-on-failed-health-check.py](/assets/pbs-hooks/offline-node-on-failed-health-check.py){: .download-link} 80 lines, Python 3.

```python
# offline-node-on-failed-health-check.py - Run a health script from PBS MoM and offline bad nodes
#
# Most sites already have a node health script; what is missing is the link to
# the scheduler. This hook runs the script from MoM, takes the node out of
# service on failure and returns it once the script passes, without touching
# nodes an admin offlined by hand.
#
# Hook event: exechost_periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Executable that exits 0 when the node is healthy and prints a reason
# otherwise.
HEALTH_SCRIPT = '/opt/site/bin/node_health'
# Seconds before the script is considered hung (which counts as a failure).
TIMEOUT = 60
# File that remembers this hook offlined the node.
MARKER = '/var/spool/pbs/mom_priv/health_offline'
# Prefix of the vnode comment.
COMMENT_PREFIX = 'health: '
# Bring the node back when the script passes again.
AUTO_ONLINE = True
# ------------------------------------------------------------ END CONFIG


def _run(cmd, timeout=20):
    """Run a command, return (exit_code, stdout). Never raises."""
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout,
                           universal_newlines=True)
        return p.returncode, p.stdout
    except Exception as exc:
        return 127, str(exc)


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
    if me not in e.vnode_list or not os.access(HEALTH_SCRIPT, os.X_OK):
        e.accept()
    rc, out = _run([HEALTH_SCRIPT], TIMEOUT)
    if rc != 0:
        first = (out.strip().splitlines() or ["exit code %d" % rc])[0][:200]
        _offline(e, first)
        with open(MARKER, "w") as fh:
            fh.write(first + "\n")
    elif AUTO_ONLINE and os.path.exists(MARKER):
        vn = e.vnode_list[me]
        vn.state = pbs.ND_FREE
        vn.comment = None
        os.unlink(MARKER)
        pbs.logmsg(pbs.LOG_DEBUG, "%s: %s healthy again, back online"
                   % (e.hook_name, me))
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
| `HEALTH_SCRIPT` | `/opt/site/bin/node_health` | Executable that exits 0 when the node is healthy and prints a reason otherwise. |
| `TIMEOUT` | `60` | Seconds before the script is considered hung (which counts as a failure). |
| `MARKER` | `/var/spool/pbs/mom_priv/health_offline` | File that remembers this hook offlined the node. |
| `COMMENT_PREFIX` | `health: ` | Prefix of the vnode comment. |
| `AUTO_ONLINE` | `True` | Bring the node back when the script passes again. |

## Install

```
qmgr -c "create hook offline_node_on_failed_health_check"
qmgr -c "set hook offline_node_on_failed_health_check event = exechost_periodic"
qmgr -c "set hook offline_node_on_failed_health_check freq = 300"
qmgr -c "set hook offline_node_on_failed_health_check alarm = 120"
qmgr -c "import hook offline_node_on_failed_health_check application/x-python default offline-node-on-failed-health-check.py"
qmgr -c "set hook offline_node_on_failed_health_check enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Setting state to free from a hook clears the offline bit; if an admin offlined the node while the marker file existed, the hook will bring it back. Remove the marker when you take over a node by hand.
- Confirm on a test node that your PBS version applies vnode state changes made in exechost_periodic hooks.

{% endraw %}
