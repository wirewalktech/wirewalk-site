---
layout: script
title: "Cap the total cores a single PBS job can request"
seo_title: "Cap the total cores a single PBS job can request"
description: "PBS queuejob hook that adds up ncpus across all select chunks and rejects jobs above a per-queue core limit, before they clog the queue."
summary: "One oversized request can sit at the top of the queue and hold back everything behind it while the scheduler drains nodes for it. This hook sets a ceiling on job size per queue."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "cap-total-cores-per-job.py"
download: /assets/pbs-hooks/cap-total-cores-per-job.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs max cores per job", "pbs limit job size", "pbs ncpus limit hook", "pbs large job blocks queue"]
related:
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
  - { slug: route-by-core-count, title: "Route PBS jobs by total core count" }
  - { slug: limit-queued-core-hours-per-user, title: "Limit the core-hours one user can have queued in PBS" }
  - { slug: require-select-syntax, title: "Reject old nodes= and ncpus= PBS requests" }
  - { slug: default-mem-per-cpu, title: "Fill in PBS memory from cores when none is requested" }
---
{% raw %}
## What it does

- Computes the job-wide core count from the select statement, or from Resource_List.ncpus for old-style requests.
- Looks up the limit for the submission queue.
- Rejects jobs above the limit with the number they asked for and the number allowed.

## The script

[Download cap-total-cores-per-job.py](/assets/pbs-hooks/cap-total-cores-per-job.py){: .download-link} 82 lines, Python 3.

```python
# cap-total-cores-per-job.py - Cap the total cores a single PBS job can request
#
# One oversized request can sit at the top of the queue and hold back
# everything behind it while the scheduler drains nodes for it. This hook sets
# a ceiling on job size per queue.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Largest total ncpus per job, per queue.
MAX_CORES = {'debug': 64, 'workq': 2048}
# Limit for queues not listed.
DEFAULT_MAX_CORES = 2048
# Users that are never rejected.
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
    if e.requestor in EXEMPT_USERS:
        e.accept()
    cores = _total(job, "ncpus", 1)
    queue = _qname(job)
    limit = MAX_CORES.get(queue, DEFAULT_MAX_CORES)
    if cores > limit:
        e.reject("job requests %d cores; queue '%s' allows at most %d per job."
                 % (cores, queue or "default", limit))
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
| `MAX_CORES` | `{'debug': 64, 'workq': 2048}` | Largest total ncpus per job, per queue. |
| `DEFAULT_MAX_CORES` | `2048` | Limit for queues not listed. |
| `EXEMPT_USERS` | `['root']` | Users that are never rejected. |

## Install

```
qmgr -c "create hook cap_total_cores_per_job"
qmgr -c "set hook cap_total_cores_per_job event = queuejob"
qmgr -c "import hook cap_total_cores_per_job application/x-python default cap-total-cores-per-job.py"
qmgr -c "set hook cap_total_cores_per_job enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
