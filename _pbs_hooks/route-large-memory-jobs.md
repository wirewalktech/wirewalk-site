---
layout: script
title: "Route high-memory PBS jobs to the himem queue"
seo_title: "Route high-memory PBS jobs to the himem queue"
description: "PBS queuejob hook that sends jobs whose memory per chunk exceeds standard node memory to the high-memory queue, and keeps small jobs out of it."
summary: "High-memory nodes are few, so they should run only the jobs that cannot fit elsewhere. This hook routes by the largest chunk: big chunks go to himem, small chunks are refused there."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "PBS queuejob hook"
code_language: python
filename: "route-large-memory-jobs.py"
download: /assets/pbs-hooks/route-large-memory-jobs.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs himem queue", "pbs route by memory", "pbs large memory nodes policy", "pbs keep small jobs off bigmem"]
related:
  - { slug: cap-memory-per-cpu, title: "Cap memory per CPU in PBS job requests" }
  - { slug: route-by-walltime, title: "Route PBS jobs to short, medium or long queues" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route PBS jobs that request GPUs to the GPU queue" }
  - { slug: route-by-core-count, title: "Route PBS jobs by total core count" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
---
{% raw %}
## What it does

- Finds the largest mem value of any select chunk.
- Routes jobs above STANDARD_NODE_GB to HIMEM_QUEUE when no queue was named.
- Rejects jobs that name HIMEM_QUEUE but would fit on a standard node.

## The script

[Download route-large-memory-jobs.py](/assets/pbs-hooks/route-large-memory-jobs.py){: .download-link} 82 lines, Python 3.

```python
# route-large-memory-jobs.py - Route high-memory PBS jobs to the himem queue
#
# High-memory nodes are few, so they should run only the jobs that cannot fit
# elsewhere. This hook routes by the largest chunk: big chunks go to himem,
# small chunks are refused there.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Usable memory of a standard node in GB.
STANDARD_NODE_GB = 256
# Queue that serves the large-memory nodes.
HIMEM_QUEUE = 'himem'
# Reject jobs in the himem queue that fit on a standard node.
BLOCK_SMALL_IN_HIMEM = True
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


def main(e):
    job = e.job
    sizes = [pbs.size_to_kbytes(pbs.size(r["mem"])) / 1048576.0
             for _, r in _chunks(job) if "mem" in r]
    if not sizes and _rl(job, "mem") is not None:
        sizes = [pbs.size_to_kbytes(_rl(job, "mem")) / 1048576.0]
    biggest = max(sizes) if sizes else 0.0
    queue = _qname(job)
    if biggest > STANDARD_NODE_GB:
        if not queue:
            dest = pbs.server().queue(HIMEM_QUEUE)
            if dest is None:
                e.reject("queue '%s' does not exist." % HIMEM_QUEUE)
            job.queue = dest
        elif queue != HIMEM_QUEUE:
            e.reject("A %.0f GB chunk does not fit on nodes of queue '%s'. "
                     "Use -q %s." % (biggest, queue, HIMEM_QUEUE))
    elif queue == HIMEM_QUEUE and BLOCK_SMALL_IN_HIMEM:
        e.reject("Queue '%s' is for chunks above %d GB; this job's largest "
                 "chunk is %.0f GB." % (HIMEM_QUEUE, STANDARD_NODE_GB, biggest))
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
| `STANDARD_NODE_GB` | `256` | Usable memory of a standard node in GB. |
| `HIMEM_QUEUE` | `himem` | Queue that serves the large-memory nodes. |
| `BLOCK_SMALL_IN_HIMEM` | `True` | Reject jobs in the himem queue that fit on a standard node. |

## Install

```
qmgr -c "create hook route_large_memory_jobs"
qmgr -c "set hook route_large_memory_jobs event = queuejob"
qmgr -c "import hook route_large_memory_jobs application/x-python default route-large-memory-jobs.py"
qmgr -c "set hook route_large_memory_jobs enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
