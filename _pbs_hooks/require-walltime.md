---
layout: script
title: "Require a walltime on every PBS job"
seo_title: "Require a walltime on every PBS job"
description: "PBS queuejob hook that rejects any job submitted without a walltime request, so the scheduler can backfill and plan reservations accurately."
summary: "Jobs without a walltime get the queue or server default, which is usually far too long and defeats backfill. This hook makes users state how long the job needs."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "require-walltime.py"
download: /assets/pbs-hooks/require-walltime.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs require walltime", "pbs hook reject job without walltime", "qsub walltime mandatory", "openpbs queuejob hook example"]
related:
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
  - { slug: default-walltime-by-queue, title: "Set a default PBS walltime per queue" }
  - { slug: reject-short-walltime-jobs, title: "Reject very short PBS jobs outside the debug queue" }
  - { slug: require-memory-request, title: "Require a memory request on every PBS job" }
  - { slug: recheck-limits-on-qmove, title: "Re-check walltime and size limits on PBS qmove" }
---
{% raw %}
## What it does

- Reads Resource_List.walltime from the job being submitted.
- Accepts the job if a walltime is present or the queue is listed as exempt.
- Otherwise rejects it with a message showing the qsub syntax to use.

## The script

[Download require-walltime.py](/assets/pbs-hooks/require-walltime.py){: .download-link} 53 lines, Python 3.

```python
# require-walltime.py - Require a walltime on every PBS job
#
# Jobs without a walltime get the queue or server default, which is usually
# far too long and defeats backfill. This hook makes users state how long the
# job needs.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues where a missing walltime is allowed (they should have
# resources_default.walltime set).
EXEMPT_QUEUES = ['interactive']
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


def main(e):
    job = e.job
    if e.requestor in EXEMPT_USERS or _qname(job) in EXEMPT_QUEUES:
        e.accept()
    if _rl(job, "walltime") is None:
        e.reject("No walltime requested. Add one, for example: "
                 "qsub -l walltime=02:00:00 ...")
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
| `EXEMPT_QUEUES` | `['interactive']` | Queues where a missing walltime is allowed (they should have resources_default.walltime set). |
| `EXEMPT_USERS` | `['root']` | Users that are never rejected. |

## Install

```
qmgr -c "create hook require_walltime"
qmgr -c "set hook require_walltime event = queuejob"
qmgr -c "import hook require_walltime application/x-python default require-walltime.py"
qmgr -c "set hook require_walltime enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Jobs routed later into an exempt queue are still checked against the queue named at submission.

{% endraw %}
