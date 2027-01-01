---
layout: script
title: "Keep CPU-only jobs out of the PBS GPU queue"
seo_title: "Keep CPU-only jobs out of the PBS GPU queue"
description: "PBS queuejob hook that rejects jobs submitted to GPU queues without an ngpus request, so GPU nodes are not filled with CPU-only work."
summary: "GPU nodes have plenty of cores, so CPU-only jobs submitted to the GPU queue run fine and leave the GPUs idle but unreachable. This hook requires a GPU request in GPU queues."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "PBS queuejob hook"
code_language: python
filename: "require-gpu-request-in-gpu-queue.py"
download: /assets/pbs-hooks/require-gpu-request-in-gpu-queue.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs gpu queue cpu only jobs", "pbs require ngpus", "pbs gpu nodes idle gpus", "pbs gpu policy hook"]
related:
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route PBS jobs that request GPUs to the GPU queue" }
  - { slug: cap-gpus-per-job, title: "Cap GPUs per job and per chunk in PBS" }
  - { slug: enforce-cpus-per-gpu, title: "Enforce a CPU-to-GPU ratio in PBS GPU requests" }
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
---
{% raw %}
## What it does

- Applies to queues listed in GPU_QUEUES.
- Adds up ngpus over the select chunks or the job-wide request.
- Rejects jobs that request none, with the syntax to use.

## The script

[Download require-gpu-request-in-gpu-queue.py](/assets/pbs-hooks/require-gpu-request-in-gpu-queue.py){: .download-link} 79 lines, Python 3.

```python
# require-gpu-request-in-gpu-queue.py - Keep CPU-only jobs out of the PBS GPU queue
#
# GPU nodes have plenty of cores, so CPU-only jobs submitted to the GPU queue
# run fine and leave the GPUs idle but unreachable. This hook requires a GPU
# request in GPU queues.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues that serve GPU nodes.
GPU_QUEUES = ['gpu', 'gpu-debug']
# Users allowed to run CPU-only jobs there (for maintenance).
EXEMPT_USERS = ['root']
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
    queue = _qname(job)
    if queue not in GPU_QUEUES or e.requestor in EXEMPT_USERS:
        e.accept()
    if _total(job, "ngpus") <= 0:
        e.reject("Queue '%s' is for GPU jobs. Request GPUs, for example "
                 "-l select=1:ncpus=8:ngpus=1, or use a CPU queue." % queue)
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
| `GPU_QUEUES` | `['gpu', 'gpu-debug']` | Queues that serve GPU nodes. |
| `EXEMPT_USERS` | `['root']` | Users allowed to run CPU-only jobs there (for maintenance). |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource ngpus type=long,flag=nh"
qmgr -c "create hook require_gpu_request_in_gpu_queue"
qmgr -c "set hook require_gpu_request_in_gpu_queue event = queuejob"
qmgr -c "import hook require_gpu_request_in_gpu_queue application/x-python default require-gpu-request-in-gpu-queue.py"
qmgr -c "set hook require_gpu_request_in_gpu_queue enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
