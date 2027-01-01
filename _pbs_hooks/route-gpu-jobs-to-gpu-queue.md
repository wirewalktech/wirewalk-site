---
layout: script
title: "Route PBS jobs that request GPUs to the GPU queue"
seo_title: "Route PBS jobs that request GPUs to the GPU queue"
description: "PBS queuejob hook that moves any job requesting ngpus into the GPU queue when the user did not choose a queue, and rejects GPU requests elsewhere."
summary: "Users forget -q gpu, and a GPU request in a CPU queue either never runs or runs with the wrong limits. This hook puts GPU work where it belongs at submission."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "PBS queuejob hook"
code_language: python
filename: "route-gpu-jobs-to-gpu-queue.py"
download: /assets/pbs-hooks/route-gpu-jobs-to-gpu-queue.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs gpu queue routing", "pbs ngpus wrong queue", "pbs hook set queue", "pbs route gpu jobs"]
related:
  - { slug: require-gpu-request-in-gpu-queue, title: "Keep CPU-only jobs out of the PBS GPU queue" }
  - { slug: cap-gpus-per-job, title: "Cap GPUs per job and per chunk in PBS" }
  - { slug: route-by-walltime, title: "Route PBS jobs to short, medium or long queues" }
  - { slug: route-large-memory-jobs, title: "Route high-memory PBS jobs to the himem queue" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
---
{% raw %}
## What it does

- Adds up ngpus across the select chunks.
- If GPUs are requested and no queue was named, sets the job's queue to GPU_QUEUE.
- If a non-GPU queue was named explicitly, rejects or moves the job according to MOVE_EXPLICIT.

## The script

[Download route-gpu-jobs-to-gpu-queue.py](/assets/pbs-hooks/route-gpu-jobs-to-gpu-queue.py){: .download-link} 88 lines, Python 3.

```python
# route-gpu-jobs-to-gpu-queue.py - Route PBS jobs that request GPUs to the GPU queue
#
# Users forget -q gpu, and a GPU request in a CPU queue either never runs or
# runs with the wrong limits. This hook puts GPU work where it belongs at
# submission.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queue that serves GPU nodes.
GPU_QUEUE = 'gpu'
# Other queues where GPU requests are valid.
OTHER_GPU_QUEUES = ['gpu-debug', 'interactive-gpu']
# Move jobs that named a non-GPU queue instead of rejecting them.
MOVE_EXPLICIT = False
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
    if _total(job, "ngpus") <= 0:
        e.accept()
    queue = _qname(job)
    if queue == GPU_QUEUE or queue in OTHER_GPU_QUEUES:
        e.accept()
    if queue and not MOVE_EXPLICIT:
        e.reject("This job requests GPUs but queue '%s' has none. Use -q %s."
                 % (queue, GPU_QUEUE))
    target = pbs.server().queue(GPU_QUEUE)
    if target is None:
        e.reject("GPU queue '%s' does not exist; contact the administrators."
                 % GPU_QUEUE)
    job.queue = target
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
| `GPU_QUEUE` | `gpu` | Queue that serves GPU nodes. |
| `OTHER_GPU_QUEUES` | `['gpu-debug', 'interactive-gpu']` | Other queues where GPU requests are valid. |
| `MOVE_EXPLICIT` | `False` | Move jobs that named a non-GPU queue instead of rejecting them. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource ngpus type=long,flag=nh"
qmgr -c "create hook route_gpu_jobs_to_gpu_queue"
qmgr -c "set hook route_gpu_jobs_to_gpu_queue event = queuejob"
qmgr -c "import hook route_gpu_jobs_to_gpu_queue application/x-python default route-gpu-jobs-to-gpu-queue.py"
qmgr -c "set hook route_gpu_jobs_to_gpu_queue enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- ngpus is a site-defined custom resource; the name must match what your GPU nodes advertise.

{% endraw %}
