---
layout: script
title: "Route PBS jobs to short, medium or long queues"
seo_title: "Route PBS jobs to short, medium or long queues"
description: "PBS queuejob hook that picks the queue from the requested walltime when the user named none, so short jobs get the fast queue without thinking about it."
summary: "Most users submit everything to the default queue, so short jobs wait behind long ones even when a short queue exists. This hook sorts jobs by walltime at submission."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "PBS queuejob hook"
code_language: python
filename: "route-by-walltime.py"
download: /assets/pbs-hooks/route-by-walltime.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs route queue by walltime", "pbs routing queue alternative", "pbs short queue automatic", "pbs hook job.queue"]
related:
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
  - { slug: route-by-core-count, title: "Route PBS jobs by total core count" }
  - { slug: route-large-memory-jobs, title: "Route high-memory PBS jobs to the himem queue" }
  - { slug: route-by-unix-group, title: "Route PBS jobs to a queue by Unix group" }
  - { slug: reject-short-walltime-jobs, title: "Reject very short PBS jobs outside the debug queue" }
---
{% raw %}
## What it does

- Only acts when the job did not name a queue, or named the routing queue.
- Walks the (limit, queue) table in order and picks the first queue whose limit covers the walltime.
- Rejects jobs longer than every limit.

## The script

[Download route-by-walltime.py](/assets/pbs-hooks/route-by-walltime.py){: .download-link} 67 lines, Python 3.

```python
# route-by-walltime.py - Route PBS jobs to short, medium or long queues
#
# Most users submit everything to the default queue, so short jobs wait behind
# long ones even when a short queue exists. This hook sorts jobs by walltime
# at submission.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Ordered list of [max walltime, queue].
TIERS = [['02:00:00', 'short'], ['24:00:00', 'medium'], ['168:00:00', 'long']]
# Queue name that means 'choose for me'.
ROUTING_QUEUE = 'workq'
# Queue for jobs with no walltime; they should get a short default there.
NO_WALLTIME_QUEUE = 'short'
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    queue = _qname(job)
    if queue and queue != ROUTING_QUEUE:
        e.accept()
    wt = _rl(job, "walltime")
    target = NO_WALLTIME_QUEUE
    if wt is not None:
        target = None
        for limit, name in TIERS:
            if int(wt) <= int(pbs.duration(limit)):
                target = name
                break
        if target is None:
            e.reject("walltime %s is longer than any queue allows (%s)."
                     % (wt, TIERS[-1][0]))
    dest = pbs.server().queue(target)
    if dest is None:
        e.reject("queue '%s' does not exist; contact the administrators." % target)
    job.queue = dest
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
| `TIERS` | `[['02:00:00', 'short'], ['24:00:00', 'medium'], ['168:00:00…` | Ordered list of [max walltime, queue]. |
| `ROUTING_QUEUE` | `workq` | Queue name that means 'choose for me'. |
| `NO_WALLTIME_QUEUE` | `short` | Queue for jobs with no walltime; they should get a short default there. |

## Install

```
qmgr -c "create hook route_by_walltime"
qmgr -c "set hook route_by_walltime event = queuejob"
qmgr -c "import hook route_by_walltime application/x-python default route-by-walltime.py"
qmgr -c "set hook route_by_walltime enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- A PBS routing queue with resources_max.walltime on each destination does the same natively; the hook gives an immediate error and a single table.

{% endraw %}
