---
layout: script
title: "Start large PBS jobs only outside business hours"
seo_title: "Start large PBS jobs only outside business hours"
description: "PBS runjob hook that refuses to start jobs above a core count during weekday working hours and sets their start time to the evening instead."
summary: "Draining nodes for one huge job during the day leaves the cluster idle just when interactive and short work is busiest. This hook lets the scheduler start big jobs only at night and on weekends."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "PBS runjob hook"
code_language: python
filename: "defer-large-jobs-to-off-hours.py"
download: /assets/pbs-hooks/defer-large-jobs-to-off-hours.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs run large jobs at night", "pbs runjob hook execution_time", "pbs defer job start", "pbs business hours policy"]
related:
  - { slug: hold-jobs-crossing-maintenance, title: "Keep PBS jobs from running into a maintenance window" }
  - { slug: cap-total-cores-per-job, title: "Cap the total cores a single PBS job can request" }
  - { slug: cap-deferred-start-time, title: "Limit how far ahead PBS jobs can be deferred" }
  - { slug: set-preempt-targets-for-urgent-queue, title: "Limit which PBS jobs an urgent queue may preempt" }
  - { slug: tolerate-node-failures-for-large-jobs, title: "Let large PBS jobs tolerate node failures at start" }
---
{% raw %}
## What it does

- Accepts every job at or below BIG_JOB_CORES and every job outside the busy window.
- For a large job inside the window, sets Execution_Time to the end of the window.
- Rejects the run request, so the job waits until that time without being retried each cycle.

## The script

[Download defer-large-jobs-to-off-hours.py](/assets/pbs-hooks/defer-large-jobs-to-off-hours.py){: .download-link} 86 lines, Python 3.

```python
# defer-large-jobs-to-off-hours.py - Start large PBS jobs only outside business hours
#
# Draining nodes for one huge job during the day leaves the cluster idle just
# when interactive and short work is busiest. This hook lets the scheduler
# start big jobs only at night and on weekends.
#
# Hook event: runjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Jobs with more cores than this are deferred.
BIG_JOB_CORES = 2048
# Start of the busy window, local time, 24h.
BUSY_START_HOUR = 8
# End of the busy window.
BUSY_END_HOUR = 18
# Days the window applies to, Monday=0.
BUSY_WEEKDAYS = [0, 1, 2, 3, 4]
# Queues that are never deferred.
EXEMPT_QUEUES = ['priority']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _chunks(job):
    """Return [(count, {resource: value}), ...] parsed from the select spec."""
    sel = _rl(job, "select")
    out = []
    if sel is None:
        return out
    for part in str(sel).split("+"):
        fields = part.split(":")
        count = 1
        if fields and fields[0].isdigit():
            count = int(fields.pop(0))
        out.append((count, dict(f.split("=", 1) for f in fields if "=" in f)))
    return out


def _total(job, name, per_chunk_default=0):
    """Job-wide total of an integer resource: from select when present,
    otherwise from the job-wide Resource_List value."""
    chunks = _chunks(job)
    if chunks:
        return sum(n * int(r.get(name, per_chunk_default)) for n, r in chunks)
    val = _rl(job, name)
    return int(val) if val is not None else 0


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue in EXEMPT_QUEUES or _total(job, "ncpus", 1) <= BIG_JOB_CORES:
        e.accept()
    now = time.time()
    lt = time.localtime(now)
    if lt.tm_wday not in BUSY_WEEKDAYS or \
            not BUSY_START_HOUR <= lt.tm_hour < BUSY_END_HOUR:
        e.accept()
    start = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, BUSY_END_HOUR,
                         0, 0, 0, 0, -1))
    job.Execution_Time = int(start)
    e.reject("large job deferred until %02d:00 (more than %d cores during "
             "business hours)" % (BUSY_END_HOUR, BIG_JOB_CORES))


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
| `BIG_JOB_CORES` | `2048` | Jobs with more cores than this are deferred. |
| `BUSY_START_HOUR` | `8` | Start of the busy window, local time, 24h. |
| `BUSY_END_HOUR` | `18` | End of the busy window. |
| `BUSY_WEEKDAYS` | `[0, 1, 2, 3, 4]` | Days the window applies to, Monday=0. |
| `EXEMPT_QUEUES` | `['priority']` | Queues that are never deferred. |

## Install

```
qmgr -c "create hook defer_large_jobs_to_off_hours"
qmgr -c "set hook defer_large_jobs_to_off_hours event = runjob"
qmgr -c "import hook defer_large_jobs_to_off_hours application/x-python default defer-large-jobs-to-off-hours.py"
qmgr -c "set hook defer_large_jobs_to_off_hours enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The hook uses the server host's local time zone.
- The scheduler has already chosen nodes when runjob fires; a rejected run costs that cycle's work for this job.

{% endraw %}
