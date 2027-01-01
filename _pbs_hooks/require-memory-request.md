---
layout: script
title: "Require a memory request on every PBS job"
seo_title: "Require a memory request on every PBS job"
description: "PBS queuejob hook that rejects jobs with no mem request in either the select statement or the job-wide resource list, preventing memory overcommit."
summary: "A job with no memory request is scheduled as if it needs none, so several can land on one node and push it into swap or the OOM killer. This hook makes the request mandatory."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "require-memory-request.py"
download: /assets/pbs-hooks/require-memory-request.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs require memory request", "pbs job without mem", "pbs select mem mandatory", "pbs node oom overcommit"]
related:
  - { slug: default-mem-per-cpu, title: "Fill in PBS memory from cores when none is requested" }
  - { slug: cap-memory-per-cpu, title: "Cap memory per CPU in PBS job requests" }
  - { slug: require-walltime, title: "Require a walltime on every PBS job" }
  - { slug: cap-total-cores-per-job, title: "Cap the total cores a single PBS job can request" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route PBS jobs that request GPUs to the GPU queue" }
---
{% raw %}
## What it does

- Parses the select statement and checks every chunk for a mem value.
- Falls back to the job-wide Resource_List.mem for old-style submissions.
- Rejects when neither is present, unless the queue is exempt.

## The script

[Download require-memory-request.py](/assets/pbs-hooks/require-memory-request.py){: .download-link} 73 lines, Python 3.

```python
# require-memory-request.py - Require a memory request on every PBS job
#
# A job with no memory request is scheduled as if it needs none, so several
# can land on one node and push it into swap or the OOM killer. This hook
# makes the request mandatory.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues where a missing memory request is allowed.
EXEMPT_QUEUES = []
# If True, every chunk of a multi-chunk select must carry its own mem value.
REQUIRE_IN_EVERY_CHUNK = True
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
    if _qname(job) in EXEMPT_QUEUES:
        e.accept()
    chunks = _chunks(job)
    if chunks:
        have = ["mem" in r for _, r in chunks]
        ok = all(have) if REQUIRE_IN_EVERY_CHUNK else any(have)
    else:
        ok = _rl(job, "mem") is not None
    if not ok:
        e.reject("No memory requested. Add mem to each chunk, for example: "
                 "qsub -l select=1:ncpus=4:mem=16gb ...")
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
| `EXEMPT_QUEUES` | `[]` | Queues where a missing memory request is allowed. |
| `REQUIRE_IN_EVERY_CHUNK` | `True` | If True, every chunk of a multi-chunk select must carry its own mem value. |

## Install

```
qmgr -c "create hook require_memory_request"
qmgr -c "set hook require_memory_request event = queuejob"
qmgr -c "import hook require_memory_request application/x-python default require-memory-request.py"
qmgr -c "set hook require_memory_request enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- If the server sets default_chunk.mem the scheduler already has a value; decide whether you want a default or a hard requirement, not both.

{% endraw %}
