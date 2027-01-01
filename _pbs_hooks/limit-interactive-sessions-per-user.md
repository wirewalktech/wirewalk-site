---
layout: script
title: "Limit concurrent interactive PBS sessions per user"
seo_title: "Limit concurrent interactive PBS sessions per user"
description: "PBS queuejob hook that counts a user's queued and running interactive jobs across all queues and rejects new qsub -I requests over a limit."
summary: "Queue run limits only work when interactive jobs live in one queue. This hook counts interactive jobs wherever they are, so a user cannot open a dozen sessions across queues."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: arrays-interactive
category_title: "Job arrays and interactive jobs"
kind_label: "PBS queuejob hook"
code_language: python
filename: "limit-interactive-sessions-per-user.py"
download: /assets/pbs-hooks/limit-interactive-sessions-per-user.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs limit interactive jobs per user", "pbs qsub -I sessions", "pbs interactive job count", "pbs max_run interactive"]
related:
  - { slug: cap-interactive-walltime, title: "Cap and default the walltime of interactive PBS jobs" }
  - { slug: route-interactive-jobs, title: "Route interactive PBS jobs to the interactive queue" }
  - { slug: kill-idle-interactive-jobs, title: "End idle interactive PBS jobs" }
  - { slug: cap-array-size, title: "Cap the size of PBS job arrays" }
  - { slug: default-project-from-group, title: "Set the PBS project from the user's Unix group" }
---
{% raw %}
## What it does

- Ignores batch submissions.
- Walks the server's jobs and counts those owned by the requestor with the interactive attribute set.
- Rejects the new session when the count has reached MAX_SESSIONS.

## The script

[Download limit-interactive-sessions-per-user.py](/assets/pbs-hooks/limit-interactive-sessions-per-user.py){: .download-link} 44 lines, Python 3.

```python
# limit-interactive-sessions-per-user.py - Limit concurrent interactive PBS sessions per user
#
# Queue run limits only work when interactive jobs live in one queue. This
# hook counts interactive jobs wherever they are, so a user cannot open a
# dozen sessions across queues.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Interactive jobs (queued or running) allowed per user.
MAX_SESSIONS = 2
# Users not subject to the limit.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    if not job.interactive or e.requestor in EXEMPT_USERS:
        e.accept()
    count = 0
    for other in pbs.server().jobs():
        if other.interactive and \
                str(other.Job_Owner or "").split("@")[0] == e.requestor:
            count += 1
    if count >= MAX_SESSIONS:
        e.reject("You already have %d interactive job(s); the limit is %d. "
                 "Close one first (qdel)." % (count, MAX_SESSIONS))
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
| `MAX_SESSIONS` | `2` | Interactive jobs (queued or running) allowed per user. |
| `EXEMPT_USERS` | `['root']` | Users not subject to the limit. |

## Install

```
qmgr -c "create hook limit_interactive_sessions_per_user"
qmgr -c "set hook limit_interactive_sessions_per_user event = queuejob"
qmgr -c "import hook limit_interactive_sessions_per_user application/x-python default limit-interactive-sessions-per-user.py"
qmgr -c "set hook limit_interactive_sessions_per_user enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Walks the server's job list on each interactive submission.

{% endraw %}
