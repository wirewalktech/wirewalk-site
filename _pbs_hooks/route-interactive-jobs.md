---
layout: script
title: "Route interactive PBS jobs to the interactive queue"
seo_title: "Route interactive PBS jobs to the interactive queue"
description: "PBS queuejob hook that moves qsub -I sessions into the interactive queue and rejects batch jobs there, keeping interactive nodes responsive."
summary: "Interactive sessions need to start within seconds, which only works on a small pool kept free of batch work. This hook steers qsub -I there and keeps batch jobs out."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "PBS queuejob hook"
code_language: python
filename: "route-interactive-jobs.py"
download: /assets/pbs-hooks/route-interactive-jobs.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs interactive queue", "pbs qsub -I routing", "pbs interactive jobs wait", "pbs block batch in interactive queue"]
related:
  - { slug: cap-interactive-walltime, title: "Cap and default the walltime of interactive PBS jobs" }
  - { slug: limit-interactive-sessions-per-user, title: "Limit concurrent interactive PBS sessions per user" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route PBS jobs that request GPUs to the GPU queue" }
  - { slug: route-by-walltime, title: "Route PBS jobs to short, medium or long queues" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
---
{% raw %}
## What it does

- Detects interactive jobs from the interactive attribute.
- Moves an interactive job that named no queue into INTERACTIVE_QUEUE.
- Rejects batch jobs submitted to INTERACTIVE_QUEUE, and interactive jobs in queues that do not allow them.

## The script

[Download route-interactive-jobs.py](/assets/pbs-hooks/route-interactive-jobs.py){: .download-link} 52 lines, Python 3.

```python
# route-interactive-jobs.py - Route interactive PBS jobs to the interactive queue
#
# Interactive sessions need to start within seconds, which only works on a
# small pool kept free of batch work. This hook steers qsub -I there and keeps
# batch jobs out.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queue for qsub -I sessions.
INTERACTIVE_QUEUE = 'interactive'
# Other queues where interactive jobs are accepted.
ALSO_ALLOWED = ['debug', 'interactive-gpu']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    queue = _qname(job)
    if job.interactive:
        if not queue:
            dest = pbs.server().queue(INTERACTIVE_QUEUE)
            if dest is None:
                e.reject("queue '%s' does not exist." % INTERACTIVE_QUEUE)
            job.queue = dest
        elif queue != INTERACTIVE_QUEUE and queue not in ALSO_ALLOWED:
            e.reject("Interactive jobs are not accepted in queue '%s'. Use "
                     "qsub -I -q %s." % (queue, INTERACTIVE_QUEUE))
    elif queue == INTERACTIVE_QUEUE:
        e.reject("Queue '%s' is for interactive sessions (qsub -I) only."
                 % INTERACTIVE_QUEUE)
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
| `INTERACTIVE_QUEUE` | `interactive` | Queue for qsub -I sessions. |
| `ALSO_ALLOWED` | `['debug', 'interactive-gpu']` | Other queues where interactive jobs are accepted. |

## Install

```
qmgr -c "create hook route_interactive_jobs"
qmgr -c "set hook route_interactive_jobs event = queuejob"
qmgr -c "import hook route_interactive_jobs application/x-python default route-interactive-jobs.py"
qmgr -c "set hook route_interactive_jobs enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
