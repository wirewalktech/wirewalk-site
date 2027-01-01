---
layout: script
title: "Throttle PBS job submissions per user per minute"
seo_title: "Throttle PBS job submissions per user per minute"
description: "PBS queuejob hook that counts each user's recent submissions in a small state file and rejects qsub calls above a per-minute rate."
summary: "A shell loop that calls qsub thousands of times can make the server unresponsive for everyone. This hook rate-limits submissions per user and points the user at job arrays."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "PBS queuejob hook"
code_language: python
filename: "throttle-submission-rate.py"
download: /assets/pbs-hooks/throttle-submission-rate.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qsub loop overload", "pbs submission rate limit", "pbs throttle qsub", "pbs server slow many submissions"]
related:
  - { slug: limit-queued-core-hours-per-user, title: "Limit the core-hours one user can have queued in PBS" }
  - { slug: cap-array-size, title: "Cap the size of PBS job arrays" }
  - { slug: reject-duplicate-queued-jobs, title: "Reject accidental duplicate PBS submissions" }
  - { slug: block-suspended-users, title: "Block PBS submissions from suspended users" }
  - { slug: default-project-from-group, title: "Set the PBS project from the user's Unix group" }
---
{% raw %}
## What it does

- Keeps one state file per user holding the timestamps of recent submissions.
- Drops timestamps older than WINDOW_SECONDS and counts the rest.
- Rejects when the count has reached MAX_PER_WINDOW; otherwise records this submission.

## The script

[Download throttle-submission-rate.py](/assets/pbs-hooks/throttle-submission-rate.py){: .download-link} 61 lines, Python 3.

```python
# throttle-submission-rate.py - Throttle PBS job submissions per user per minute
#
# A shell loop that calls qsub thousands of times can make the server
# unresponsive for everyone. This hook rate-limits submissions per user and
# points the user at job arrays.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import re
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Submissions allowed per user per window.
MAX_PER_WINDOW = 60
# Length of the window.
WINDOW_SECONDS = 60
# Directory for per-user state files (created if missing, on the server host).
STATE_DIR = '/var/spool/pbs/site/submit_rate'
# Users not subject to the limit.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def main(e):
    user = e.requestor
    if user in EXEMPT_USERS or not re.match(r"^[A-Za-z0-9_.-]+$", user):
        e.accept()
    now = time.time()
    if not os.path.isdir(STATE_DIR):
        os.makedirs(STATE_DIR, 0o700)
    path = os.path.join(STATE_DIR, user)
    stamps = []
    try:
        with open(path) as fh:
            stamps = [float(x) for x in fh.read().split()]
    except (IOError, OSError, ValueError):
        pass
    stamps = [t for t in stamps if now - t < WINDOW_SECONDS]
    if len(stamps) >= MAX_PER_WINDOW:
        e.reject("Too many submissions: %d in the last %d seconds. Use a job "
                 "array (qsub -J) for many similar jobs."
                 % (len(stamps), WINDOW_SECONDS))
    stamps.append(now)
    with open(path, "w") as fh:
        fh.write(" ".join("%.1f" % t for t in stamps))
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
| `MAX_PER_WINDOW` | `60` | Submissions allowed per user per window. |
| `WINDOW_SECONDS` | `60` | Length of the window. |
| `STATE_DIR` | `/var/spool/pbs/site/submit_rate` | Directory for per-user state files (created if missing, on the server host). |
| `EXEMPT_USERS` | `['root']` | Users not subject to the limit. |

## Install

```
qmgr -c "create hook throttle_submission_rate"
qmgr -c "set hook throttle_submission_rate event = queuejob"
qmgr -c "import hook throttle_submission_rate application/x-python default throttle-submission-rate.py"
qmgr -c "set hook throttle_submission_rate enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Each submission does a small read and write on the server host's disk. Put STATE_DIR on local storage, not NFS.

{% endraw %}
