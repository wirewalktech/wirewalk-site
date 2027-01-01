---
layout: script
title: "Limit how far ahead PBS jobs can be deferred"
seo_title: "Limit how far ahead PBS jobs can be deferred"
description: "PBS queuejob and modifyjob hook that rejects qsub -a start times further in the future than a set number of days, so queues are not used as calendars."
summary: "Jobs parked months ahead with qsub -a count against queue limits, survive maintenance in odd states and are usually forgotten. This hook limits the deferral window."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob and modifyjob hook"
code_language: python
filename: "cap-deferred-start-time.py"
download: /assets/pbs-hooks/cap-deferred-start-time.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qsub -a limit", "pbs execution_time far future", "pbs deferred jobs policy", "pbs waiting state jobs"]
related:
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
  - { slug: limit-queued-core-hours-per-user, title: "Limit the core-hours one user can have queued in PBS" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large PBS jobs only outside business hours" }
  - { slug: require-rerunnable-in-preempt-queue, title: "Require rerunnable jobs in a preemptible PBS queue" }
---
{% raw %}
## What it does

- Reads Execution_Time from the submission or the qalter request.
- Compares it with the current time plus MAX_DEFER_DAYS.
- Rejects later start times; leaves system-initiated changes alone.

## The script

[Download cap-deferred-start-time.py](/assets/pbs-hooks/cap-deferred-start-time.py){: .download-link} 48 lines, Python 3.

```python
# cap-deferred-start-time.py - Limit how far ahead PBS jobs can be deferred
#
# Jobs parked months ahead with qsub -a count against queue limits, survive
# maintenance in odd states and are usually forgotten. This hook limits the
# deferral window.
#
# Hook event: queuejob,modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Furthest a job may be deferred with qsub -a or qalter -a.
MAX_DEFER_DAYS = 14
# Users that are never rejected.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in EXEMPT_USERS:
        e.accept()
    when = e.job.Execution_Time
    if not when:
        e.accept()
    horizon = time.time() + MAX_DEFER_DAYS * 86400
    if int(when) > horizon:
        e.reject("Start time is more than %d days ahead. Resubmit closer to the "
                 "date." % MAX_DEFER_DAYS)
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
| `MAX_DEFER_DAYS` | `14` | Furthest a job may be deferred with qsub -a or qalter -a. |
| `EXEMPT_USERS` | `['root']` | Users that are never rejected. |

## Install

```
qmgr -c "create hook cap_deferred_start_time"
qmgr -c "set hook cap_deferred_start_time event = \"queuejob,modifyjob\""
qmgr -c "import hook cap_deferred_start_time application/x-python default cap-deferred-start-time.py"
qmgr -c "set hook cap_deferred_start_time enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
