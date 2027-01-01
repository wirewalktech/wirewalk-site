---
layout: script
title: "Route PBS jobs by total core count"
seo_title: "Route PBS jobs by total core count"
description: "PBS queuejob hook that sends single-node jobs and multi-node jobs to different queues based on total ncpus, when the user did not pick a queue."
summary: "Serial and small threaded jobs fragment the nodes that large MPI jobs need. Splitting them into separate queues, mapped to separate node pools, keeps both moving."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "PBS queuejob hook"
code_language: python
filename: "route-by-core-count.py"
download: /assets/pbs-hooks/route-by-core-count.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs route by ncpus", "pbs small and large job queues", "pbs serial jobs fragment nodes", "pbs queue by job size"]
related:
  - { slug: route-by-walltime, title: "Route PBS jobs to short, medium or long queues" }
  - { slug: cap-total-cores-per-job, title: "Cap the total cores a single PBS job can request" }
  - { slug: require-whole-node-core-counts, title: "Require whole-node core counts in a PBS queue" }
  - { slug: route-by-unix-group, title: "Route PBS jobs to a queue by Unix group" }
  - { slug: update-allocation-ledger, title: "Deduct used core-hours from a ledger when PBS jobs end" }
---
{% raw %}
## What it does

- Computes total cores from the select statement.
- Only acts on jobs that named no queue.
- Sets the queue to SMALL_QUEUE at or below the threshold, LARGE_QUEUE above it.

## The script

[Download route-by-core-count.py](/assets/pbs-hooks/route-by-core-count.py){: .download-link} 82 lines, Python 3.

```python
# route-by-core-count.py - Route PBS jobs by total core count
#
# Serial and small threaded jobs fragment the nodes that large MPI jobs need.
# Splitting them into separate queues, mapped to separate node pools, keeps
# both moving.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Jobs with at most this many cores go to SMALL_QUEUE.
SMALL_MAX_CORES = 32
# Queue for small jobs.
SMALL_QUEUE = 'small'
# Queue for everything bigger.
LARGE_QUEUE = 'large'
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
    if _qname(job):
        e.accept()
    cores = _total(job, "ncpus", 1) or 1
    name = SMALL_QUEUE if cores <= SMALL_MAX_CORES else LARGE_QUEUE
    dest = pbs.server().queue(name)
    if dest is None:
        e.reject("queue '%s' does not exist; contact the administrators." % name)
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
| `SMALL_MAX_CORES` | `32` | Jobs with at most this many cores go to SMALL_QUEUE. |
| `SMALL_QUEUE` | `small` | Queue for small jobs. |
| `LARGE_QUEUE` | `large` | Queue for everything bigger. |

## Install

```
qmgr -c "create hook route_by_core_count"
qmgr -c "set hook route_by_core_count event = queuejob"
qmgr -c "import hook route_by_core_count application/x-python default route-by-core-count.py"
qmgr -c "set hook route_by_core_count enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
