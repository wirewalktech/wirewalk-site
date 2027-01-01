---
layout: script
title: "Offline PBS nodes whose clock has drifted"
seo_title: "Offline PBS nodes whose clock has drifted"
description: "PBS exechost_periodic hook that asks chrony for the node's time offset and offlines the node when it exceeds a threshold or chrony does not answer."
summary: "Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes build tools rebuild everything. This hook checks the offset reported by chrony and removes badly drifted nodes."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: health-load
category_title: "Node health and custom resources"
kind_label: "PBS exechost_periodic hook"
code_language: python
filename: "check-clock-drift.py"
download: /assets/pbs-hooks/check-clock-drift.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs node clock drift", "pbs chrony check", "pbs time sync node health", "pbs kerberos clock skew jobs fail"]
related:
  - { slug: offline-node-on-failed-health-check, title: "Run a health script from PBS MoM and offline bad nodes" }
  - { slug: check-infiniband-link, title: "Offline PBS nodes whose InfiniBand link is down" }
  - { slug: check-memory-errors, title: "Offline PBS nodes with uncorrectable memory errors" }
  - { slug: detect-load-without-jobs, title: "Flag PBS nodes that are busy but run no jobs" }
  - { slug: summarize-offline-nodes, title: "Summarize offline and down PBS nodes with reasons" }
---
{% raw %}
## What it does

- Runs chronyc tracking and parses the 'System time' line.
- Compares the absolute offset in seconds with MAX_OFFSET_SECONDS.
- Offlines the node when the offset is too large, or when chrony cannot be queried and REQUIRE_CHRONY is True.

## The script

[Download check-clock-drift.py](/assets/pbs-hooks/check-clock-drift.py){: .download-link} 69 lines, Python 3.

```python
# check-clock-drift.py - Offline PBS nodes whose clock has drifted
#
# Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes
# build tools rebuild everything. This hook checks the offset reported by
# chrony and removes badly drifted nodes.
#
# Hook event: exechost_periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to chronyc.
CHRONYC = '/usr/bin/chronyc'
# Largest tolerated offset from NTP time.
MAX_OFFSET_SECONDS = 1.0
# Treat an unreachable chronyd as a failure.
REQUIRE_CHRONY = False
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'clock: '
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
    rc, out = _run([CHRONYC, "tracking"], 15)
    m = re.search(r"System time\s*:\s*([0-9.]+) seconds", out) if rc == 0 else None
    if m is None:
        if REQUIRE_CHRONY:
            _offline(e, "chronyd does not answer")
        e.accept()
    offset = float(m.group(1))
    if offset > MAX_OFFSET_SECONDS:
        _offline(e, "clock is %.3f s off" % offset)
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
| `CHRONYC` | `/usr/bin/chronyc` | Path to chronyc. |
| `MAX_OFFSET_SECONDS` | `1.0` | Largest tolerated offset from NTP time. |
| `REQUIRE_CHRONY` | `False` | Treat an unreachable chronyd as a failure. |
| `COMMENT_PREFIX` | `clock: ` | Prefix of the vnode comment set when the node is offlined. |

## Install

```
qmgr -c "create hook check_clock_drift"
qmgr -c "set hook check_clock_drift event = exechost_periodic"
qmgr -c "set hook check_clock_drift freq = 900"
qmgr -c "import hook check_clock_drift application/x-python default check-clock-drift.py"
qmgr -c "set hook check_clock_drift enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
