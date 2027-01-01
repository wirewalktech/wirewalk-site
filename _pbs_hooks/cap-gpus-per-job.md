---
layout: script
title: "Cap GPUs per job and per chunk in PBS"
seo_title: "Cap GPUs per job and per chunk in PBS"
description: "PBS queuejob hook that limits the total number of GPUs one job may request, with a separate lower limit for debug and interactive queues."
summary: "GPUs are the scarcest resource on most clusters, and a single job asking for all of them blocks everyone else for its whole walltime. This hook sets a per-job ceiling by queue."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "PBS queuejob hook"
code_language: python
filename: "cap-gpus-per-job.py"
download: /assets/pbs-hooks/cap-gpus-per-job.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs max gpus per job", "pbs ngpus limit", "pbs gpu hogging", "pbs gpu queue limits"]
related:
  - { slug: require-gpu-request-in-gpu-queue, title: "Keep CPU-only jobs out of the PBS GPU queue" }
  - { slug: enforce-cpus-per-gpu, title: "Enforce a CPU-to-GPU ratio in PBS GPU requests" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route PBS jobs that request GPUs to the GPU queue" }
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
---
{% raw %}
## What it does

- Adds up ngpus over all select chunks.
- Looks up the limit for the submission queue, falling back to the default.
- Rejects jobs above the limit with both numbers in the message.

## The script

[Download cap-gpus-per-job.py](/assets/pbs-hooks/cap-gpus-per-job.py){: .download-link} 83 lines, Python 3.

```python
# cap-gpus-per-job.py - Cap GPUs per job and per chunk in PBS
#
# GPUs are the scarcest resource on most clusters, and a single job asking for
# all of them blocks everyone else for its whole walltime. This hook sets a
# per-job ceiling by queue.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Most GPUs per job, per queue.
MAX_GPUS = {'gpu-debug': 1, 'interactive-gpu': 1, 'gpu': 16}
# Limit for queues not listed.
DEFAULT_MAX_GPUS = 8
# Users not subject to the limit.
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
    gpus = _total(job, "ngpus")
    if gpus <= 0 or e.requestor in EXEMPT_USERS:
        e.accept()
    queue = _qname(job)
    limit = MAX_GPUS.get(queue, DEFAULT_MAX_GPUS)
    if gpus > limit:
        e.reject("job requests %d GPUs; queue '%s' allows %d per job."
                 % (gpus, queue or "default", limit))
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
| `MAX_GPUS` | `{'gpu-debug': 1, 'interactive-gpu': 1, 'gpu': 16}` | Most GPUs per job, per queue. |
| `DEFAULT_MAX_GPUS` | `8` | Limit for queues not listed. |
| `EXEMPT_USERS` | `['root']` | Users not subject to the limit. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource ngpus type=long,flag=nh"
qmgr -c "create hook cap_gpus_per_job"
qmgr -c "set hook cap_gpus_per_job event = queuejob"
qmgr -c "import hook cap_gpus_per_job application/x-python default cap-gpus-per-job.py"
qmgr -c "set hook cap_gpus_per_job enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- This is a per-job cap. Use max_run_res.ngpus on the queue or server to limit a user's GPUs across running jobs.

{% endraw %}
