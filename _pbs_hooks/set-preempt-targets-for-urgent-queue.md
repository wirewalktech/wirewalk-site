---
layout: script
title: "Limit which PBS jobs an urgent queue may preempt"
seo_title: "Limit which PBS jobs an urgent queue may preempt"
description: "PBS queuejob hook that sets Resource_List.preempt_targets on jobs in an urgent queue, so they preempt only scavenger-queue work and nothing else."
summary: "By default a high-priority job may preempt any lower-priority job, including long production runs. Setting preempt_targets per job restricts the victims to queues that were designed to be interrupted."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "PBS queuejob hook"
code_language: python
filename: "set-preempt-targets-for-urgent-queue.py"
download: /assets/pbs-hooks/set-preempt-targets-for-urgent-queue.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs preempt_targets", "pbs urgent queue preemption", "pbs limit preemption victims", "pbs scavenger queue preempt"]
related:
  - { slug: require-rerunnable-in-preempt-queue, title: "Require rerunnable jobs in a preemptible PBS queue" }
  - { slug: cap-user-priority, title: "Cap the priority users can give their own PBS jobs" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large PBS jobs only outside business hours" }
  - { slug: limit-queued-core-hours-per-user, title: "Limit the core-hours one user can have queued in PBS" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
---
{% raw %}
## What it does

- Applies to jobs submitted to queues in the TARGETS table.
- Sets Resource_List.preempt_targets to the configured list for that queue.
- Removes any preempt_targets a user tried to set elsewhere when STRIP_ELSEWHERE is True.

## The script

[Download set-preempt-targets-for-urgent-queue.py](/assets/pbs-hooks/set-preempt-targets-for-urgent-queue.py){: .download-link} 54 lines, Python 3.

```python
# set-preempt-targets-for-urgent-queue.py - Limit which PBS jobs an urgent queue may preempt
#
# By default a high-priority job may preempt any lower-priority job, including
# long production runs. Setting preempt_targets per job restricts the victims
# to queues that were designed to be interrupted.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# preempt_targets value per submission queue.
TARGETS = {'urgent': 'queue=scavenger,queue=low'}
# Reject user-supplied preempt_targets in other queues.
STRIP_ELSEWHERE = True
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
    queue = _qname(job)
    if queue in TARGETS:
        job.Resource_List["preempt_targets"] = TARGETS[queue]
        e.accept()
    if STRIP_ELSEWHERE and _rl(job, "preempt_targets") is not None:
        e.reject("preempt_targets can only be used in queue(s): %s"
                 % ", ".join(sorted(TARGETS)))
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
| `TARGETS` | `{'urgent': 'queue=scavenger,queue=low'}` | preempt_targets value per submission queue. |
| `STRIP_ELSEWHERE` | `True` | Reject user-supplied preempt_targets in other queues. |

## Install

```
qmgr -c "create hook set_preempt_targets_for_urgent_queue"
qmgr -c "set hook set_preempt_targets_for_urgent_queue event = queuejob"
qmgr -c "import hook set_preempt_targets_for_urgent_queue application/x-python default set-preempt-targets-for-urgent-queue.py"
qmgr -c "set hook set_preempt_targets_for_urgent_queue enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Preemption itself is configured in the scheduler (preemptive_sched, preempt_prio, preempt_order); this hook only narrows the targets.

{% endraw %}
