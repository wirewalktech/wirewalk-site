---
layout: script
title: "End idle interactive PBS jobs"
seo_title: "End idle interactive PBS jobs"
description: "PBS exechost_periodic hook that tracks CPU time of interactive jobs on the node and deletes sessions that have used no CPU for a set period."
summary: "Interactive sessions left at a shell prompt overnight hold resources that nobody is using. This hook watches each interactive job's CPU time and ends sessions that have not advanced for a configurable period."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: arrays-interactive
category_title: "Job arrays and interactive jobs"
kind_label: "PBS exechost_periodic hook"
code_language: python
filename: "kill-idle-interactive-jobs.py"
download: /assets/pbs-hooks/kill-idle-interactive-jobs.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs idle interactive job kill", "pbs interactive session timeout", "pbs exechost_periodic job delete", "pbs idle gpu session"]
related:
  - { slug: cap-interactive-walltime, title: "Cap and default the walltime of interactive PBS jobs" }
  - { slug: limit-interactive-sessions-per-user, title: "Limit concurrent interactive PBS sessions per user" }
  - { slug: route-interactive-jobs, title: "Route interactive PBS jobs to the interactive queue" }
  - { slug: cap-array-size, title: "Cap the size of PBS job arrays" }
---
{% raw %}
## What it does

- For each interactive job whose primary MoM is this host, reads resources_used.cput.
- Remembers in a state file when each job's CPU time last increased.
- Deletes jobs idle for longer than IDLE_LIMIT_SECONDS and logs the action against the job.

## The script

[Download kill-idle-interactive-jobs.py](/assets/pbs-hooks/kill-idle-interactive-jobs.py){: .download-link} 66 lines, Python 3.

```python
# kill-idle-interactive-jobs.py - End idle interactive PBS jobs
#
# Interactive sessions left at a shell prompt overnight hold resources that
# nobody is using. This hook watches each interactive job's CPU time and ends
# sessions that have not advanced for a configurable period.
#
# Hook event: exechost_periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Seconds without CPU progress before a session is ended.
IDLE_LIMIT_SECONDS = 7200
# CPU seconds that count as activity between two checks.
MIN_CPU_DELTA = 2
# Where per-job progress is remembered.
STATE_FILE = '/var/spool/pbs/mom_priv/idle_interactive.json'
# Log idle sessions without deleting them.
DRY_RUN = False
# ------------------------------------------------------------ END CONFIG


def main(e):
    now = time.time()
    try:
        with open(STATE_FILE) as fh:
            state = json.load(fh)
    except (IOError, OSError, ValueError):
        state = {}
    new_state = {}
    for jid in e.job_list.keys():
        job = e.job_list[jid]
        if not job.interactive or not job.in_ms_mom():
            continue
        try:
            cput = int(job.resources_used["cput"] or 0)
        except Exception:
            cput = 0
        last_cput, since = state.get(jid, [cput, now])
        if cput - last_cput >= MIN_CPU_DELTA:
            last_cput, since = cput, now
        new_state[jid] = [last_cput, since]
        if now - since > IDLE_LIMIT_SECONDS:
            pbs.logjobmsg(jid, "%s: interactive job idle for %d s%s"
                          % (e.hook_name, now - since,
                             "" if DRY_RUN else ", deleting"))
            if not DRY_RUN:
                job.delete()
    with open(STATE_FILE, "w") as fh:
        json.dump(new_state, fh)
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
| `IDLE_LIMIT_SECONDS` | `7200` | Seconds without CPU progress before a session is ended. |
| `MIN_CPU_DELTA` | `2` | CPU seconds that count as activity between two checks. |
| `STATE_FILE` | `/var/spool/pbs/mom_priv/idle_interactive.json` | Where per-job progress is remembered. |
| `DRY_RUN` | `False` | Log idle sessions without deleting them. |

## Install

```
qmgr -c "create hook kill_idle_interactive_jobs"
qmgr -c "set hook kill_idle_interactive_jobs event = exechost_periodic"
qmgr -c "set hook kill_idle_interactive_jobs freq = 300"
qmgr -c "import hook kill_idle_interactive_jobs application/x-python default kill-idle-interactive-jobs.py"
qmgr -c "set hook kill_idle_interactive_jobs enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- A session waiting on a long sleep or on I/O looks idle. Announce the policy and start with DRY_RUN.
- CPU time is only refreshed at MoM's polling interval, so keep the hook frequency at or above it.

{% endraw %}
