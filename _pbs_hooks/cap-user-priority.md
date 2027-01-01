---
layout: script
title: "Cap the priority users can give their own PBS jobs"
seo_title: "Cap the priority users can give their own PBS jobs"
description: "PBS queuejob and modifyjob hook that clamps or rejects qsub -p values above a ceiling for ordinary users, so job priority cannot be self-awarded."
summary: "If the job sort formula includes job priority, any user can jump the queue with qsub -p 1023. This hook keeps user-set priority at or below a ceiling while operators can still raise it."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "PBS queuejob and modifyjob hook"
code_language: python
filename: "cap-user-priority.py"
download: /assets/pbs-hooks/cap-user-priority.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qsub -p priority limit", "pbs job_priority abuse", "pbs cap priority hook", "pbs job sort formula priority"]
related:
  - { slug: set-preempt-targets-for-urgent-queue, title: "Limit which PBS jobs an urgent queue may preempt" }
  - { slug: limit-queued-core-hours-per-user, title: "Limit the core-hours one user can have queued in PBS" }
  - { slug: restrict-qalter-walltime-increase, title: "Stop users extending PBS walltime with qalter" }
  - { slug: throttle-submission-rate, title: "Throttle PBS job submissions per user per minute" }
  - { slug: restrict-qmove-destinations, title: "Control which PBS queues users can qmove jobs into" }
---
{% raw %}
## What it does

- Reads the Priority attribute from the submission or qalter request.
- Leaves values at or below MAX_USER_PRIORITY alone.
- Clamps higher values to the ceiling, or rejects them when REJECT is True.

## The script

[Download cap-user-priority.py](/assets/pbs-hooks/cap-user-priority.py){: .download-link} 49 lines, Python 3.

```python
# cap-user-priority.py - Cap the priority users can give their own PBS jobs
#
# If the job sort formula includes job priority, any user can jump the queue
# with qsub -p 1023. This hook keeps user-set priority at or below a ceiling
# while operators can still raise it.
#
# Hook event: queuejob,modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Highest Priority a normal user may set (range is -1024 to 1023).
MAX_USER_PRIORITY = 0
# Reject instead of clamping.
REJECT = False
# Users who may set any priority.
OPERATORS = ['root']
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    job = e.job
    if job.Priority is None or str(job.Priority) == "":
        e.accept()
    if int(str(job.Priority)) > MAX_USER_PRIORITY:
        if REJECT:
            e.reject("Priority above %d is reserved for operators." % MAX_USER_PRIORITY)
        job.Priority = MAX_USER_PRIORITY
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
| `MAX_USER_PRIORITY` | `0` | Highest Priority a normal user may set (range is -1024 to 1023). |
| `REJECT` | `False` | Reject instead of clamping. |
| `OPERATORS` | `['root']` | Users who may set any priority. |

## Install

```
qmgr -c "create hook cap_user_priority"
qmgr -c "set hook cap_user_priority event = \"queuejob,modifyjob\""
qmgr -c "import hook cap_user_priority application/x-python default cap-user-priority.py"
qmgr -c "set hook cap_user_priority enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 5 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
