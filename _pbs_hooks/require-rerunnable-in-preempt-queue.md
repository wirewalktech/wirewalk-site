---
layout: script
title: "Require rerunnable jobs in a preemptible PBS queue"
seo_title: "Require rerunnable jobs in a preemptible PBS queue"
description: "PBS queuejob hook that rejects qsub -r n in queues whose jobs may be preempted by requeue, and marks interactive work as not accepted there."
summary: "A low-priority queue that is preempted by requeue only works if its jobs can be rerun. A job submitted with -r n is killed instead of requeued, which surprises the user and wastes the run."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "require-rerunnable-in-preempt-queue.py"
download: /assets/pbs-hooks/require-rerunnable-in-preempt-queue.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs preemption requeue rerunnable", "pbs qsub -r n", "pbs scavenger queue", "pbs preempt_order requeue"]
related:
  - { slug: set-preempt-targets-for-urgent-queue, title: "Limit which PBS jobs an urgent queue may preempt" }
  - { slug: rerun-job-on-node-failure, title: "Requeue PBS jobs that exit with infrastructure error codes" }
  - { slug: cap-interactive-walltime, title: "Cap and default the walltime of interactive PBS jobs" }
  - { slug: require-walltime, title: "Require a walltime on every PBS job" }
  - { slug: default-walltime-by-queue, title: "Set a default PBS walltime per queue" }
---
{% raw %}
## What it does

- Applies only to queues in PREEMPTIBLE_QUEUES.
- Rejects jobs with Rerunable set to false and interactive jobs, which cannot be rerun.
- With FORCE set, flips Rerunable to true instead of rejecting.

## The script

[Download require-rerunnable-in-preempt-queue.py](/assets/pbs-hooks/require-rerunnable-in-preempt-queue.py){: .download-link} 52 lines, Python 3.

```python
# require-rerunnable-in-preempt-queue.py - Require rerunnable jobs in a preemptible PBS queue
#
# A low-priority queue that is preempted by requeue only works if its jobs can
# be rerun. A job submitted with -r n is killed instead of requeued, which
# surprises the user and wastes the run.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues whose jobs are preempted by requeue.
PREEMPTIBLE_QUEUES = ['scavenger', 'low']
# Set Rerunable=True on the job instead of rejecting.
FORCE = False
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    queue = _qname(job)
    if queue not in PREEMPTIBLE_QUEUES:
        e.accept()
    if job.interactive:
        e.reject("Queue '%s' is preemptible; interactive jobs cannot be requeued "
                 "and are not accepted there." % queue)
    rerun = job.Rerunable
    if rerun is not None and str(rerun) in ("0", "False", "false", "n"):
        if FORCE:
            job.Rerunable = True
            e.accept()
        e.reject("Queue '%s' is preemptible: jobs must be rerunnable. Remove "
                 "'-r n' and make the job restart-safe." % queue)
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
| `PREEMPTIBLE_QUEUES` | `['scavenger', 'low']` | Queues whose jobs are preempted by requeue. |
| `FORCE` | `False` | Set Rerunable=True on the job instead of rejecting. |

## Install

```
qmgr -c "create hook require_rerunnable_in_preempt_queue"
qmgr -c "set hook require_rerunnable_in_preempt_queue event = queuejob"
qmgr -c "import hook require_rerunnable_in_preempt_queue application/x-python default require-rerunnable-in-preempt-queue.py"
qmgr -c "set hook require_rerunnable_in_preempt_queue enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 5 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
