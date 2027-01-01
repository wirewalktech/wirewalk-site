---
layout: script
title: "Reject accidental duplicate PBS submissions"
seo_title: "Reject accidental duplicate PBS submissions"
description: "PBS queuejob hook that rejects a job when the same user already has a queued job with the same name, queue and resource request, catching double submits."
summary: "A script run twice or a retry loop without a check leaves pairs of identical jobs that waste allocation and overwrite each other's output. This hook spots exact repeats while the first copy is still queued."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "PBS queuejob hook"
code_language: python
filename: "reject-duplicate-queued-jobs.py"
download: /assets/pbs-hooks/reject-duplicate-queued-jobs.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs duplicate job submission", "pbs double submit guard", "pbs same job queued twice", "pbs hook server jobs iterate"]
related:
  - { slug: throttle-submission-rate, title: "Throttle PBS job submissions per user per minute" }
  - { slug: limit-queued-core-hours-per-user, title: "Limit the core-hours one user can have queued in PBS" }
  - { slug: sanitize-job-name, title: "Enforce a naming pattern for PBS jobs" }
  - { slug: block-suspended-users, title: "Block PBS submissions from suspended users" }
  - { slug: block-direct-submission-to-execution-queues, title: "Force PBS submissions through the routing queue" }
---
{% raw %}
## What it does

- Builds a signature from the job name, queue, select statement and walltime.
- Compares it with the signature of each queued job the user already has.
- Rejects on a match unless the job name is on the ignore list or the job is an array.

## The script

[Download reject-duplicate-queued-jobs.py](/assets/pbs-hooks/reject-duplicate-queued-jobs.py){: .download-link} 66 lines, Python 3.

```python
# reject-duplicate-queued-jobs.py - Reject accidental duplicate PBS submissions
#
# A script run twice or a retry loop without a check leaves pairs of identical
# jobs that waste allocation and overwrite each other's output. This hook
# spots exact repeats while the first copy is still queued.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Job names that are never treated as duplicates.
IGNORE_NAMES = ['STDIN']
# Users not subject to the check.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _sig(job):
    queue = str(job.queue) if job.queue else ""
    return (str(job.Job_Name or ""), queue, str(_rl(job, "select") or ""),
            str(_rl(job, "ncpus") or ""), int(_rl(job, "walltime") or 0))


def main(e):
    job = e.job
    name = str(job.Job_Name or "")
    if e.requestor in EXEMPT_USERS or not name or name in IGNORE_NAMES:
        e.accept()
    if job.array_indices_submitted:
        e.accept()
    mine = _sig(job)
    for other in pbs.server().jobs():
        if str(other.Job_Owner or "").split("@")[0] != e.requestor:
            continue
        if other.job_state != pbs.JOB_STATE_QUEUED:
            continue
        theirs = _sig(other)
        # a job submitted without -q shows its assigned queue once queued
        if theirs[0] == mine[0] and theirs[2:] == mine[2:] and \
                (not mine[1] or mine[1] == theirs[1]):
            e.reject("An identical job named '%s' is already queued (%s). "
                     "Delete it first or change the job name."
                     % (name, other.id))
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
| `IGNORE_NAMES` | `['STDIN']` | Job names that are never treated as duplicates. |
| `EXEMPT_USERS` | `['root']` | Users not subject to the check. |

## Install

```
qmgr -c "create hook reject_duplicate_queued_jobs"
qmgr -c "set hook reject_duplicate_queued_jobs event = queuejob"
qmgr -c "import hook reject_duplicate_queued_jobs application/x-python default reject-duplicate-queued-jobs.py"
qmgr -c "set hook reject_duplicate_queued_jobs enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Parameter sweeps that reuse one job name and differ only in environment variables look identical; tell users to vary the name or use arrays.
- Walks the server's job list on every submission.

{% endraw %}
