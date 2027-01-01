---
layout: script
title: "Stop users extending PBS walltime with qalter"
seo_title: "Stop users extending PBS walltime with qalter"
description: "PBS modifyjob hook that lets only operators raise a job's walltime after submission, while still allowing users to lower it or alter other attributes."
summary: "If users can qalter walltime upward, every limit checked at submission can be undone a minute later. This hook lets walltime go down for anyone and up only for listed operators."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS modifyjob hook"
code_language: python
filename: "restrict-qalter-walltime-increase.py"
download: /assets/pbs-hooks/restrict-qalter-walltime-increase.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qalter walltime restrict", "pbs modifyjob hook", "pbs users extend walltime", "pbs lock running job attributes"]
related:
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
  - { slug: lock-account-after-submission, title: "Lock the PBS account and project after submission" }
  - { slug: audit-qalter-changes, title: "Audit every qalter change to PBS jobs" }
  - { slug: validate-job-dependencies, title: "Validate PBS job dependencies at submission" }
  - { slug: lock-reservation-times, title: "Stop users extending PBS reservations" }
---
{% raw %}
## What it does

- Ignores changes made by the server, scheduler or MoM.
- Compares the new walltime in the request with the job's current value.
- Rejects an increase unless the requestor is in OPERATORS; optionally blocks all walltime changes on running jobs.

## The script

[Download restrict-qalter-walltime-increase.py](/assets/pbs-hooks/restrict-qalter-walltime-increase.py){: .download-link} 58 lines, Python 3.

```python
# restrict-qalter-walltime-increase.py - Stop users extending PBS walltime with qalter
#
# If users can qalter walltime upward, every limit checked at submission can
# be undone a minute later. This hook lets walltime go down for anyone and up
# only for listed operators.
#
# Hook event: modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Users allowed to raise walltime.
OPERATORS = ['root']
# Also reject any user walltime change once the job is running.
LOCK_RUNNING_JOBS = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    new = _rl(e.job, "walltime")
    if new is None:
        e.accept()  # this qalter does not touch walltime
    old = _rl(e.job_o, "walltime")
    running = e.job_o.job_state == pbs.JOB_STATE_RUNNING
    if running and LOCK_RUNNING_JOBS:
        e.reject("walltime of a running job can only be changed by an operator.")
    if old is not None and int(new) > int(old):
        e.reject("walltime can be lowered but not raised (%s -> %s). Ask the "
                 "operators if the job needs more time." % (old, new))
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
| `OPERATORS` | `['root']` | Users allowed to raise walltime. |
| `LOCK_RUNNING_JOBS` | `True` | Also reject any user walltime change once the job is running. |

## Install

```
qmgr -c "create hook restrict_qalter_walltime_increase"
qmgr -c "set hook restrict_qalter_walltime_increase event = modifyjob"
qmgr -c "import hook restrict_qalter_walltime_increase application/x-python default restrict-qalter-walltime-increase.py"
qmgr -c "set hook restrict_qalter_walltime_increase enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 5 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Operators are a static list here; the hook does not read the server's managers and operators attributes.

{% endraw %}
