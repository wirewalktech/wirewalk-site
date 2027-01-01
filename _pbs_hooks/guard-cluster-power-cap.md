---
layout: script
title: "Delay large PBS jobs while the cluster is near its power cap"
seo_title: "Delay large PBS jobs while the cluster is near its power cap"
description: "PBS runjob hook that adds up node_power_w over all vnodes and refuses to start jobs above a core count while the total is over a configured cap."
summary: "Sites with a contracted power limit or limited cooling need the scheduler to stop adding load when draw is high. This hook uses the per-node power figures to hold back big job starts until draw falls."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: energy-power
category_title: "Energy and power"
kind_label: "PBS runjob hook"
code_language: python
filename: "guard-cluster-power-cap.py"
download: /assets/pbs-hooks/guard-cluster-power-cap.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs power cap", "pbs limit cluster power", "pbs runjob hook reject", "pbs energy aware job start"]
related:
  - { slug: publish-node-power-draw, title: "Publish each PBS node's power draw as a resource" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large PBS jobs only outside business hours" }
  - { slug: record-job-energy, title: "Record the CPU energy used by each PBS job" }
  - { slug: set-cpu-governor-for-jobs, title: "Switch the CPU governor when PBS jobs start and end" }
  - { slug: tolerate-node-failures-for-large-jobs, title: "Let large PBS jobs tolerate node failures at start" }
---
{% raw %}
## What it does

- Sums resources_available.node_power_w over the server's vnodes.
- Accepts every job when the total is under POWER_CAP_KW, and small jobs always.
- Rejects the start of jobs above BIG_JOB_CORES while over the cap, so they stay queued.

## The script

[Download guard-cluster-power-cap.py](/assets/pbs-hooks/guard-cluster-power-cap.py){: .download-link} 57 lines, Python 3.

```python
# guard-cluster-power-cap.py - Delay large PBS jobs while the cluster is near its power cap
#
# Sites with a contracted power limit or limited cooling need the scheduler to
# stop adding load when draw is high. This hook uses the per-node power
# figures to hold back big job starts until draw falls.
#
# Hook event: runjob
# Needs site-defined custom resource(s): node_power_w
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Total CPU package power at which large starts are held back.
POWER_CAP_KW = 400.0
# Jobs with more cores than this are delayed while over the cap.
BIG_JOB_CORES = 256
# Queues never delayed.
EXEMPT_QUEUES = ['priority']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue in EXEMPT_QUEUES or int(_rl(job, "ncpus") or 0) <= BIG_JOB_CORES:
        e.accept()
    total_w = 0
    for vn in pbs.server().vnodes():
        try:
            total_w += int(vn.resources_available["node_power_w"] or 0)
        except Exception:
            pass
    if total_w / 1000.0 > POWER_CAP_KW:
        e.reject("cluster draw %.0f kW is over the %.0f kW cap; large job starts "
                 "are delayed" % (total_w / 1000.0, POWER_CAP_KW))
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
| `POWER_CAP_KW` | `400.0` | Total CPU package power at which large starts are held back. |
| `BIG_JOB_CORES` | `256` | Jobs with more cores than this are delayed while over the cap. |
| `EXEMPT_QUEUES` | `['priority']` | Queues never delayed. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource node_power_w type=long,flag=h"
qmgr -c "create hook guard_cluster_power_cap"
qmgr -c "set hook guard_cluster_power_cap event = runjob"
qmgr -c "import hook guard_cluster_power_cap application/x-python default guard-cluster-power-cap.py"
qmgr -c "set hook guard_cluster_power_cap enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The scheduler retries a rejected job on later cycles; while over the cap each retry walks every vnode. Raise BIG_JOB_CORES or lengthen the scheduler cycle if this shows up in cycle time.
- The figure is only as current as the publishing hook's interval, and it reacts after the fact: it cannot predict what a new job will draw.

{% endraw %}
