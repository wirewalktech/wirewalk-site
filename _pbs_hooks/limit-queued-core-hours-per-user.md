---
layout: script
title: "Limit the core-hours one user can have queued in PBS"
seo_title: "Limit the core-hours one user can have queued in PBS"
description: "PBS queuejob hook that sums cores times walltime over a user's queued jobs and rejects new submissions once the total passes a ceiling."
summary: "Job-count limits treat a one-core test and a thousand-core week the same. This hook limits the queued work itself, which is what distorts start-time estimates and fairshare."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "PBS queuejob hook"
code_language: python
filename: "limit-queued-core-hours-per-user.py"
download: /assets/pbs-hooks/limit-queued-core-hours-per-user.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs limit queued jobs per user", "pbs queued core hours limit", "pbs max_queued alternative", "pbs user floods queue"]
related:
  - { slug: throttle-submission-rate, title: "Throttle PBS job submissions per user per minute" }
  - { slug: cap-total-cores-per-job, title: "Cap the total cores a single PBS job can request" }
  - { slug: reject-duplicate-queued-jobs, title: "Reject accidental duplicate PBS submissions" }
  - { slug: block-suspended-users, title: "Block PBS submissions from suspended users" }
  - { slug: update-allocation-ledger, title: "Deduct used core-hours from a ledger when PBS jobs end" }
---
{% raw %}
## What it does

- Prices the new job as total cores times walltime hours.
- Walks the server's job list and adds up the same product for the user's jobs that are queued or held.
- Rejects the new job if the sum would exceed MAX_QUEUED_CORE_HOURS.

## The script

[Download limit-queued-core-hours-per-user.py](/assets/pbs-hooks/limit-queued-core-hours-per-user.py){: .download-link} 87 lines, Python 3.

```python
# limit-queued-core-hours-per-user.py - Limit the core-hours one user can have queued in PBS
#
# Job-count limits treat a one-core test and a thousand-core week the same.
# This hook limits the queued work itself, which is what distorts start-time
# estimates and fairshare.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Most queued core-hours per user, including the job being submitted.
MAX_QUEUED_CORE_HOURS = 500000
# Hours to assume for jobs without a walltime.
ASSUMED_WALLTIME_HOURS = 24
# Users not subject to the limit.
EXEMPT_USERS = ['root']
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


def _cost(job):
    wt = _rl(job, "walltime")
    hours = int(wt) / 3600.0 if wt is not None else ASSUMED_WALLTIME_HOURS
    return (_total(job, "ncpus", 1) or 1) * hours


def main(e):
    user = e.requestor
    if user in EXEMPT_USERS:
        e.accept()
    total = _cost(e.job)
    for other in pbs.server().jobs():
        if str(other.Job_Owner or "").split("@")[0] != user:
            continue
        if other.job_state in (pbs.JOB_STATE_QUEUED, pbs.JOB_STATE_HELD,
                               pbs.JOB_STATE_WAITING):
            total += _cost(other)
    if total > MAX_QUEUED_CORE_HOURS:
        e.reject("You would have %.0f core-hours queued; the limit is %d. Wait "
                 "for some jobs to start." % (total, MAX_QUEUED_CORE_HOURS))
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
| `MAX_QUEUED_CORE_HOURS` | `500000` | Most queued core-hours per user, including the job being submitted. |
| `ASSUMED_WALLTIME_HOURS` | `24` | Hours to assume for jobs without a walltime. |
| `EXEMPT_USERS` | `['root']` | Users not subject to the limit. |

## Install

```
qmgr -c "create hook limit_queued_core_hours_per_user"
qmgr -c "set hook limit_queued_core_hours_per_user event = queuejob"
qmgr -c "import hook limit_queued_core_hours_per_user application/x-python default limit-queued-core-hours-per-user.py"
qmgr -c "set hook limit_queued_core_hours_per_user enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The hook walks every job on the server at each submission. On servers with tens of thousands of jobs, measure the cost and raise the hook alarm.
- Array jobs are priced as one job of their subjob size.

{% endraw %}
