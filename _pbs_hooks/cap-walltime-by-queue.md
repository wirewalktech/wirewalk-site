---
layout: script
title: "Cap PBS job walltime per queue"
seo_title: "Cap PBS job walltime per queue"
description: "PBS queuejob hook that rejects jobs asking for more walltime than a per-queue limit, with a clear message naming the limit and the queue."
summary: "The built-in resources_max.walltime check gives users a terse error and no hint about which queue would accept the job. This hook enforces the same kind of cap with a readable message and a table you keep in one place."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "cap-walltime-by-queue.py"
download: /assets/pbs-hooks/cap-walltime-by-queue.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs max walltime per queue", "pbs hook walltime limit", "resources_max.walltime message", "openpbs cap walltime"]
related:
  - { slug: require-walltime, title: "Require a walltime on every PBS job" }
  - { slug: route-by-walltime, title: "Route PBS jobs to short, medium or long queues" }
  - { slug: restrict-qalter-walltime-increase, title: "Stop users extending PBS walltime with qalter" }
  - { slug: reject-short-walltime-jobs, title: "Reject very short PBS jobs outside the debug queue" }
  - { slug: default-walltime-by-queue, title: "Set a default PBS walltime per queue" }
---
{% raw %}
## What it does

- Looks up the submission queue in the MAX_WALLTIME table, falling back to the DEFAULT entry.
- Compares the requested walltime in seconds against the limit.
- Rejects with the limit and the longest-running queue named, or accepts.

## The script

[Download cap-walltime-by-queue.py](/assets/pbs-hooks/cap-walltime-by-queue.py){: .download-link} 59 lines, Python 3.

```python
# cap-walltime-by-queue.py - Cap PBS job walltime per queue
#
# The built-in resources_max.walltime check gives users a terse error and no
# hint about which queue would accept the job. This hook enforces the same
# kind of cap with a readable message and a table you keep in one place.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Longest walltime allowed per queue, as HH:MM:SS.
MAX_WALLTIME = {'debug': '00:30:00', 'workq': '48:00:00', 'long': '168:00:00'}
# Limit for queues not listed, including jobs submitted without -q.
DEFAULT_MAX = '48:00:00'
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
    wt = _rl(job, "walltime")
    if wt is None or e.requestor in EXEMPT_USERS:
        e.accept()
    queue = _qname(job)
    limit = pbs.duration(MAX_WALLTIME.get(queue, DEFAULT_MAX))
    if int(wt) > int(limit):
        longest = max(MAX_WALLTIME, key=lambda q: int(pbs.duration(MAX_WALLTIME[q])))
        e.reject("walltime %s exceeds the %s limit for queue '%s'. The longest "
                 "queue is '%s' (%s)." % (wt, limit, queue or "default", longest,
                                          MAX_WALLTIME[longest]))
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
| `MAX_WALLTIME` | `{'debug': '00:30:00', 'workq': '48:00:00', 'long': '168:00:…` | Longest walltime allowed per queue, as HH:MM:SS. |
| `DEFAULT_MAX` | `48:00:00` | Limit for queues not listed, including jobs submitted without -q. |
| `EXEMPT_USERS` | `['root']` | Users that are never rejected. |

## Install

```
qmgr -c "create hook cap_walltime_by_queue"
qmgr -c "set hook cap_walltime_by_queue event = queuejob"
qmgr -c "import hook cap_walltime_by_queue application/x-python default cap-walltime-by-queue.py"
qmgr -c "set hook cap_walltime_by_queue enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Keep resources_max.walltime on the queues as well: qalter and qmove do not pass through a queuejob hook.

{% endraw %}
