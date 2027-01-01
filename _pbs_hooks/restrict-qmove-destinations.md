---
layout: script
title: "Control which PBS queues users can qmove jobs into"
seo_title: "Control which PBS queues users can qmove jobs into"
description: "PBS movejob hook that stops users moving jobs into restricted queues or out of reservation queues with qmove, while operators keep full control."
summary: "qmove lets a user sidestep the checks made at submission by moving a queued job into a queue with looser limits. This hook applies a simple allow table to moves."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "PBS movejob hook"
code_language: python
filename: "restrict-qmove-destinations.py"
download: /assets/pbs-hooks/restrict-qmove-destinations.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qmove restrict", "pbs movejob hook", "pbs move job between queues policy", "pbs bypass queue limits qmove"]
related:
  - { slug: block-direct-submission-to-execution-queues, title: "Force PBS submissions through the routing queue" }
  - { slug: recheck-limits-on-qmove, title: "Re-check walltime and size limits on PBS qmove" }
  - { slug: restrict-qalter-walltime-increase, title: "Stop users extending PBS walltime with qalter" }
  - { slug: route-interactive-jobs, title: "Route interactive PBS jobs to the interactive queue" }
  - { slug: block-exclusive-placement, title: "Block place=excl on shared PBS queues" }
---
{% raw %}
## What it does

- Ignores moves made by the server, the scheduler and listed operators.
- Rejects moves into queues on the PROTECTED_DESTINATIONS list.
- Rejects moves out of queues whose name starts with a reservation prefix.

## The script

[Download restrict-qmove-destinations.py](/assets/pbs-hooks/restrict-qmove-destinations.py){: .download-link} 52 lines, Python 3.

```python
# restrict-qmove-destinations.py - Control which PBS queues users can qmove jobs into
#
# qmove lets a user sidestep the checks made at submission by moving a queued
# job into a queue with looser limits. This hook applies a simple allow table
# to moves.
#
# Hook event: movejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Queues users may not move jobs into.
PROTECTED_DESTINATIONS = ['priority', 'himem', 'gpu']
# Jobs in queues starting with these prefixes followed by a digit (reservation
# queues) cannot be moved out.
LOCKED_SOURCE_PREFIXES = ['R', 'S']
# Users exempt from the checks.
OPERATORS = ['root']
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    dest = str(e.job.queue) if e.job.queue else ""
    src = str(e.src_queue) if e.src_queue else ""
    if dest in PROTECTED_DESTINATIONS:
        e.reject("Jobs cannot be moved into queue '%s'. Delete and resubmit "
                 "with -q %s." % (dest, dest))
    for prefix in LOCKED_SOURCE_PREFIXES:
        if re.match(r"^%s\d+$" % re.escape(prefix), src):
            e.reject("Jobs cannot be moved out of reservation queue '%s'." % src)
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
| `PROTECTED_DESTINATIONS` | `['priority', 'himem', 'gpu']` | Queues users may not move jobs into. |
| `LOCKED_SOURCE_PREFIXES` | `['R', 'S']` | Jobs in queues starting with these prefixes followed by a digit (reservation queues) cannot be moved out. |
| `OPERATORS` | `['root']` | Users exempt from the checks. |

## Install

```
qmgr -c "create hook restrict_qmove_destinations"
qmgr -c "set hook restrict_qmove_destinations event = movejob"
qmgr -c "import hook restrict_qmove_destinations application/x-python default restrict-qmove-destinations.py"
qmgr -c "set hook restrict_qmove_destinations enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Routing-queue moves are made by the server and are accepted; only user and operator qmove requests are filtered.

{% endraw %}
