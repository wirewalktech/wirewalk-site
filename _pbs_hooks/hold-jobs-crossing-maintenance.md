---
layout: script
title: "Keep PBS jobs from running into a maintenance window"
seo_title: "Keep PBS jobs from running into a maintenance window"
description: "PBS runjob hook that refuses to start a job whose walltime would overlap a maintenance window listed in a file, and defers it to the window's end."
summary: "Jobs that are still running when maintenance starts have to be killed. This hook checks each job start against a file of planned windows and makes jobs that would not finish in time wait until afterwards."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: reservations-maintenance
category_title: "Reservations and maintenance windows"
kind_label: "PBS runjob hook"
code_language: python
filename: "hold-jobs-crossing-maintenance.py"
download: /assets/pbs-hooks/hold-jobs-crossing-maintenance.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs maintenance window jobs", "pbs dedicated time alternative", "pbs runjob hook reject", "pbs drain before maintenance"]
related:
  - { slug: submission-freeze-switch, title: "Freeze PBS job submission with a flag file" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large PBS jobs only outside business hours" }
  - { slug: enable-shrink-to-fit, title: "Turn long PBS jobs into shrink-to-fit jobs" }
  - { slug: cap-reservation-size-and-duration, title: "Cap the size and length of PBS reservations" }
  - { slug: block-system-users, title: "Block root and system accounts from running PBS jobs" }
---
{% raw %}
## What it does

- Reads maintenance windows as start and end epoch times from a text file.
- Computes when the job would end if started now, using its walltime or a default.
- If that overlaps a window, sets Execution_Time to the window's end and rejects the run request.

## The script

[Download hold-jobs-crossing-maintenance.py](/assets/pbs-hooks/hold-jobs-crossing-maintenance.py){: .download-link} 70 lines, Python 3.

```python
# hold-jobs-crossing-maintenance.py - Keep PBS jobs from running into a maintenance window
#
# Jobs that are still running when maintenance starts have to be killed. This
# hook checks each job start against a file of planned windows and makes jobs
# that would not finish in time wait until afterwards.
#
# Hook event: runjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Lines of 'start_epoch end_epoch [comment]'. Generate with date +%s.
WINDOWS_FILE = '/var/spool/pbs/site/maintenance_windows'
# Walltime assumed for jobs that have none.
ASSUMED_WALLTIME = '24:00:00'
# Queues allowed to run during maintenance.
EXEMPT_QUEUES = ['maint']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _windows():
    out = []
    try:
        with open(WINDOWS_FILE) as fh:
            for line in fh:
                parts = line.split("#", 1)[0].split()
                if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                    out.append((int(parts[0]), int(parts[1])))
    except (IOError, OSError):
        pass
    return out


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue in EXEMPT_QUEUES:
        e.accept()
    now = time.time()
    wt = _rl(job, "walltime")
    end = now + int(wt if wt is not None else pbs.duration(ASSUMED_WALLTIME))
    for start, stop in _windows():
        if now < stop and end > start:
            job.Execution_Time = stop
            e.reject("job would run into maintenance starting %s; deferred "
                     "until it ends" % time.strftime("%Y-%m-%d %H:%M",
                                                     time.localtime(start)))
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
| `WINDOWS_FILE` | `/var/spool/pbs/site/maintenance_windows` | Lines of 'start_epoch end_epoch [comment]'. Generate with date +%s. |
| `ASSUMED_WALLTIME` | `24:00:00` | Walltime assumed for jobs that have none. |
| `EXEMPT_QUEUES` | `['maint']` | Queues allowed to run during maintenance. |

## Install

```
qmgr -c "create hook hold_jobs_crossing_maintenance"
qmgr -c "set hook hold_jobs_crossing_maintenance event = runjob"
qmgr -c "import hook hold_jobs_crossing_maintenance application/x-python default hold-jobs-crossing-maintenance.py"
qmgr -c "set hook hold_jobs_crossing_maintenance enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- PBS dedicated time (the dedicated_time file) is the built-in way to do this and lets the scheduler plan around the window; use the hook when you need per-queue exemptions or cannot use dedicated time.
- Deferred jobs get a start time and show state W until the window ends.

{% endraw %}
