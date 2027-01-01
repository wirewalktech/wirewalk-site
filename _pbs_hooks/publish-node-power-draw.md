---
layout: script
title: "Publish each PBS node's power draw as a resource"
seo_title: "Publish each PBS node's power draw as a resource"
description: "PBS exechost_periodic hook that derives average CPU package power from RAPL counters between runs and publishes it as node_power_w on the vnode."
summary: "To manage a power budget you first need to see power next to the scheduler's view of each node. This hook turns the RAPL energy counters into watts and publishes the figure where pbsnodes and other hooks can read it."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: energy-power
category_title: "Energy and power"
kind_label: "PBS exechost_periodic hook"
code_language: python
filename: "publish-node-power-draw.py"
download: /assets/pbs-hooks/publish-node-power-draw.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs node power draw", "pbs rapl watts resource", "pbs power monitoring hook", "pbs energy aware scheduling"]
related:
  - { slug: record-job-energy, title: "Record the CPU energy used by each PBS job" }
  - { slug: guard-cluster-power-cap, title: "Delay large PBS jobs while the cluster is near its power cap" }
  - { slug: set-cpu-governor-for-jobs, title: "Switch the CPU governor when PBS jobs start and end" }
  - { slug: publish-gpu-health, title: "Publish GPU health as a PBS node resource" }
---
{% raw %}
## What it does

- Reads the RAPL package counters and the time.
- Compares them with the previous reading kept in a state file to get average watts over the interval.
- Sets resources_available.node_power_w on the local vnode and saves the new reading.

## The script

[Download publish-node-power-draw.py](/assets/pbs-hooks/publish-node-power-draw.py){: .download-link} 68 lines, Python 3.

```python
# publish-node-power-draw.py - Publish each PBS node's power draw as a resource
#
# To manage a power budget you first need to see power next to the scheduler's
# view of each node. This hook turns the RAPL energy counters into watts and
# publishes the figure where pbsnodes and other hooks can read it.
#
# Hook event: exechost_periodic
# Needs site-defined custom resource(s): node_power_w
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import glob
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Package energy counters (microjoules).
RAPL_GLOB = '/sys/class/powercap/intel-rapl:[0-9]*/energy_uj'
# Previous reading.
STATE_FILE = '/var/spool/pbs/mom_priv/power_sample'
# Readings above this (for example after a counter wrap) are discarded.
MAX_PLAUSIBLE_W = 5000
# ------------------------------------------------------------ END CONFIG


def _rapl_joules():
    """Sum of the package energy counters in joules, or None without RAPL."""
    total, found = 0.0, False
    for path in glob.glob(RAPL_GLOB):
        try:
            with open(path) as fh:
                total += int(fh.read().strip()) / 1e6
            found = True
        except (IOError, OSError, ValueError):
            pass
    return total if found else None


def main(e):
    me = pbs.get_local_nodename()
    joules = _rapl_joules()
    if joules is None or me not in e.vnode_list:
        e.accept()
    now = time.time()
    prev = None
    try:
        with open(STATE_FILE) as fh:
            prev = [float(x) for x in fh.read().split()]
    except (IOError, OSError, ValueError):
        pass
    with open(STATE_FILE, "w") as fh:
        fh.write("%r %r\n" % (now, joules))
    if prev and len(prev) == 2 and now > prev[0]:
        watts = (joules - prev[1]) / (now - prev[0])
        if 0 <= watts <= MAX_PLAUSIBLE_W:
            e.vnode_list[me].resources_available["node_power_w"] = int(round(watts))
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
| `RAPL_GLOB` | `/sys/class/powercap/intel-rapl:[0-9]*/energy_uj` | Package energy counters (microjoules). |
| `STATE_FILE` | `/var/spool/pbs/mom_priv/power_sample` | Previous reading. |
| `MAX_PLAUSIBLE_W` | `5000` | Readings above this (for example after a counter wrap) are discarded. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource node_power_w type=long,flag=h"
qmgr -c "create hook publish_node_power_draw"
qmgr -c "set hook publish_node_power_draw event = exechost_periodic"
qmgr -c "set hook publish_node_power_draw freq = 120"
qmgr -c "import hook publish_node_power_draw application/x-python default publish-node-power-draw.py"
qmgr -c "set hook publish_node_power_draw enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- This is CPU package power. For whole-node power read the BMC (for example with ipmitool dcmi power reading) and publish that instead.
- Every update of a vnode resource is sent to the server; keep the hook frequency modest on large clusters.

{% endraw %}
