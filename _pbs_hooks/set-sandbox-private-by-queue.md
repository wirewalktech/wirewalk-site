---
layout: script
title: "Run PBS jobs in a private sandbox per queue"
seo_title: "Run PBS jobs in a private sandbox per queue"
description: "PBS queuejob hook that sets sandbox=PRIVATE for jobs in listed queues, so each job stages and runs in its own directory that PBS removes afterwards."
summary: "Jobs that run in the home directory leave temporary files behind and collide with each other. In queues meant for throwaway work, a private sandbox gives every job its own staging and execution directory."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS queuejob hook"
code_language: python
filename: "set-sandbox-private-by-queue.py"
download: /assets/pbs-hooks/set-sandbox-private-by-queue.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs sandbox private", "pbs jobdir_root", "pbs job staging directory", "pbs -W sandbox=PRIVATE"]
related:
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory on PBS nodes" }
  - { slug: remove-job-scratch-dir, title: "Remove the per-job scratch directory when a PBS job ends" }
  - { slug: join-output-by-default, title: "Join PBS stdout and stderr by default" }
  - { slug: set-default-job-umask, title: "Set a site umask for PBS job output files" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
---
{% raw %}
## What it does

- Applies to queues in PRIVATE_QUEUES.
- Sets the job's sandbox attribute to PRIVATE unless the user already chose a value.
- Leaves other queues at the default (HOME).

## The script

[Download set-sandbox-private-by-queue.py](/assets/pbs-hooks/set-sandbox-private-by-queue.py){: .download-link} 39 lines, Python 3.

```python
# set-sandbox-private-by-queue.py - Run PBS jobs in a private sandbox per queue
#
# Jobs that run in the home directory leave temporary files behind and collide
# with each other. In queues meant for throwaway work, a private sandbox gives
# every job its own staging and execution directory.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues whose jobs get sandbox=PRIVATE.
PRIVATE_QUEUES = ['ci', 'scavenger']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    if _qname(job) in PRIVATE_QUEUES and not job.sandbox:
        job.sandbox = "PRIVATE"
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
| `PRIVATE_QUEUES` | `['ci', 'scavenger']` | Queues whose jobs get sandbox=PRIVATE. |

## Install

```
qmgr -c "create hook set_sandbox_private_by_queue"
qmgr -c "set hook set_sandbox_private_by_queue event = queuejob"
qmgr -c "import hook set_sandbox_private_by_queue application/x-python default set-sandbox-private-by-queue.py"
qmgr -c "set hook set_sandbox_private_by_queue enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- With a private sandbox, output must be staged out or written to an absolute path; tell users before enabling.
- The sandbox location comes from $jobdir_root in the MoM config.

{% endraw %}
