---
layout: script
title: "Freeze PBS job submission with a flag file"
seo_title: "Freeze PBS job submission with a flag file"
description: "PBS queuejob hook that rejects all new submissions while a flag file exists and shows users the message written in that file, for outages and upgrades."
summary: "During a filesystem outage or an upgrade you want to stop new jobs arriving without stopping the server or editing every queue. Touching one file turns submissions off, and its contents tell users why."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: reservations-maintenance
category_title: "Reservations and maintenance windows"
kind_label: "PBS queuejob hook"
code_language: python
filename: "submission-freeze-switch.py"
download: /assets/pbs-hooks/submission-freeze-switch.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs disable job submission", "pbs stop qsub during maintenance", "pbs queue enabled false all", "pbs outage message users"]
related:
  - { slug: hold-jobs-crossing-maintenance, title: "Keep PBS jobs from running into a maintenance window" }
  - { slug: block-suspended-users, title: "Block PBS submissions from suspended users" }
  - { slug: restrict-reservation-creators, title: "Restrict who can create PBS reservations" }
  - { slug: cap-reservation-size-and-duration, title: "Cap the size and length of PBS reservations" }
  - { slug: restrict-submit-hosts, title: "Allow PBS job submission only from login nodes" }
---
{% raw %}
## What it does

- Checks whether FLAG_FILE exists.
- If it does, rejects the submission with the first line of the file, or a default message.
- Lets users in EXEMPT_USERS and queues in EXEMPT_QUEUES through.

## The script

[Download submission-freeze-switch.py](/assets/pbs-hooks/submission-freeze-switch.py){: .download-link} 55 lines, Python 3.

```python
# submission-freeze-switch.py - Freeze PBS job submission with a flag file
#
# During a filesystem outage or an upgrade you want to stop new jobs arriving
# without stopping the server or editing every queue. Touching one file turns
# submissions off, and its contents tell users why.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Submissions are refused while this file exists.
FLAG_FILE = '/var/spool/pbs/site/NOSUBMIT'
# Message used when the flag file is empty.
DEFAULT_MESSAGE = 'Job submission is temporarily disabled for maintenance.'
# Users who can still submit.
EXEMPT_USERS = ['root']
# Queues that stay open.
EXEMPT_QUEUES = ['maint']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    if not os.path.exists(FLAG_FILE):
        e.accept()
    if e.requestor in EXEMPT_USERS or _qname(e.job) in EXEMPT_QUEUES:
        e.accept()
    message = DEFAULT_MESSAGE
    try:
        with open(FLAG_FILE) as fh:
            first = fh.readline().strip()
            if first:
                message = first
    except (IOError, OSError):
        pass
    e.reject(message)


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
| `FLAG_FILE` | `/var/spool/pbs/site/NOSUBMIT` | Submissions are refused while this file exists. |
| `DEFAULT_MESSAGE` | `Job submission is temporarily disabled for maintenance.` | Message used when the flag file is empty. |
| `EXEMPT_USERS` | `['root']` | Users who can still submit. |
| `EXEMPT_QUEUES` | `['maint']` | Queues that stay open. |

## Install

```
qmgr -c "create hook submission_freeze_switch"
qmgr -c "set hook submission_freeze_switch event = queuejob"
qmgr -c "import hook submission_freeze_switch application/x-python default submission-freeze-switch.py"
qmgr -c "set hook submission_freeze_switch enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
