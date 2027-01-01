---
layout: script
title: "Force PBS submissions through the routing queue"
seo_title: "Force PBS submissions through the routing queue"
description: "PBS queuejob hook that rejects qsub -q to internal execution queues, so every job enters through the routing queue and gets the same checks."
summary: "When users submit straight to an execution queue they skip the routing rules that sort jobs by size and time. This hook closes that door while leaving listed queues open."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "PBS queuejob hook"
code_language: python
filename: "block-direct-submission-to-execution-queues.py"
download: /assets/pbs-hooks/block-direct-submission-to-execution-queues.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs from_route_only", "pbs routing queue enforce", "pbs block qsub -q", "pbs execution queue direct submit"]
related:
  - { slug: restrict-qmove-destinations, title: "Control which PBS queues users can qmove jobs into" }
  - { slug: route-by-walltime, title: "Route PBS jobs to short, medium or long queues" }
  - { slug: route-by-unix-group, title: "Route PBS jobs to a queue by Unix group" }
  - { slug: recheck-limits-on-qmove, title: "Re-check walltime and size limits on PBS qmove" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
---
{% raw %}
## What it does

- Accepts jobs with no queue or a queue in OPEN_QUEUES.
- Rejects submissions that name any other queue, unless the user is exempt.
- The message lists the queues users may name.

## The script

[Download block-direct-submission-to-execution-queues.py](/assets/pbs-hooks/block-direct-submission-to-execution-queues.py){: .download-link} 42 lines, Python 3.

```python
# block-direct-submission-to-execution-queues.py - Force PBS submissions through the routing queue
#
# When users submit straight to an execution queue they skip the routing rules
# that sort jobs by size and time. This hook closes that door while leaving
# listed queues open.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues users may submit to directly.
OPEN_QUEUES = ['workq', 'debug', 'interactive']
# Users who may submit anywhere.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    queue = _qname(e.job)
    if not queue or queue in OPEN_QUEUES or e.requestor in EXEMPT_USERS:
        e.accept()
    e.reject("Queue '%s' does not accept direct submissions. Submit to one of: "
             "%s" % (queue, ", ".join(OPEN_QUEUES)))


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
| `OPEN_QUEUES` | `['workq', 'debug', 'interactive']` | Queues users may submit to directly. |
| `EXEMPT_USERS` | `['root']` | Users who may submit anywhere. |

## Install

```
qmgr -c "create hook block_direct_submission_to_execution_queues"
qmgr -c "set hook block_direct_submission_to_execution_queues event = queuejob"
qmgr -c "import hook block_direct_submission_to_execution_queues application/x-python default block-direct-submission-to-execution-queues.py"
qmgr -c "set hook block_direct_submission_to_execution_queues enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Setting from_route_only=True on the execution queues is the native way to do this; the hook adds a friendlier message and an exemption list.

{% endraw %}
