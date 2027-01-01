---
layout: script
title: "Offline PBS nodes with uncorrectable memory errors"
seo_title: "Offline PBS nodes with uncorrectable memory errors"
description: "PBS exechost_periodic hook that reads the kernel EDAC counters and offlines the node when uncorrectable errors appear or correctable errors pile up."
summary: "A failing DIMM first shows as a rising count of corrected errors and then as uncorrected ones that crash jobs or corrupt results. This hook watches the EDAC counters and removes the node before users notice."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: health-load
category_title: "Node health and custom resources"
kind_label: "PBS exechost_periodic hook"
code_language: python
filename: "check-memory-errors.py"
download: /assets/pbs-hooks/check-memory-errors.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs memory errors offline node", "pbs edac hook", "pbs ecc dimm failure", "pbs node health memory"]
related:
  - { slug: offline-node-on-failed-health-check, title: "Run a health script from PBS MoM and offline bad nodes" }
  - { slug: verify-node-memory-at-startup, title: "Offline PBS nodes that boot with missing memory" }
  - { slug: publish-gpu-health, title: "Publish GPU health as a PBS node resource" }
  - { slug: check-infiniband-link, title: "Offline PBS nodes whose InfiniBand link is down" }
  - { slug: summarize-offline-nodes, title: "Summarize offline and down PBS nodes with reasons" }
---
{% raw %}
## What it does

- Sums ue_count and ce_count over all memory controllers under the EDAC sysfs directory.
- Offlines the node if any uncorrectable error is present.
- Offlines the node if correctable errors exceed MAX_CORRECTABLE since boot.

## The script

[Download check-memory-errors.py](/assets/pbs-hooks/check-memory-errors.py){: .download-link} 63 lines, Python 3.

```python
# check-memory-errors.py - Offline PBS nodes with uncorrectable memory errors
#
# A failing DIMM first shows as a rising count of corrected errors and then as
# uncorrected ones that crash jobs or corrupt results. This hook watches the
# EDAC counters and removes the node before users notice.
#
# Hook event: exechost_periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import glob
import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Glob of memory controller directories.
EDAC_GLOB = '/sys/devices/system/edac/mc/mc*'
# Correctable errors since boot that trigger an offline.
MAX_CORRECTABLE = 1000
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'memory: '
# ------------------------------------------------------------ END CONFIG


def _offline(e, reason):
    """Mark this host's vnode offline with a comment the admins can grep."""
    me = pbs.get_local_nodename()
    if me in e.vnode_list:
        vn = e.vnode_list[me]
        vn.state = pbs.ND_OFFLINE
        vn.comment = "%s%s" % (COMMENT_PREFIX, reason)
    pbs.logmsg(pbs.LOG_WARNING, "%s: offlining %s: %s" % (e.hook_name, me, reason))


def _count(name):
    total = 0
    for mc in glob.glob(EDAC_GLOB):
        try:
            with open(os.path.join(mc, name)) as fh:
                total += int(fh.read().strip() or 0)
        except (IOError, OSError, ValueError):
            pass
    return total


def main(e):
    ue, ce = _count("ue_count"), _count("ce_count")
    if ue > 0:
        _offline(e, "%d uncorrectable memory errors" % ue)
    elif ce > MAX_CORRECTABLE:
        _offline(e, "%d correctable memory errors since boot" % ce)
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
| `EDAC_GLOB` | `/sys/devices/system/edac/mc/mc*` | Glob of memory controller directories. |
| `MAX_CORRECTABLE` | `1000` | Correctable errors since boot that trigger an offline. |
| `COMMENT_PREFIX` | `memory: ` | Prefix of the vnode comment set when the node is offlined. |

## Install

```
qmgr -c "create hook check_memory_errors"
qmgr -c "set hook check_memory_errors event = exechost_periodic"
qmgr -c "set hook check_memory_errors freq = 600"
qmgr -c "import hook check_memory_errors application/x-python default check-memory-errors.py"
qmgr -c "set hook check_memory_errors enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- EDAC counters exist only when the platform's EDAC driver is loaded; on nodes without it the hook does nothing.
- Counters reset at boot, so a node rebooted and returned to service starts from zero.

{% endraw %}
