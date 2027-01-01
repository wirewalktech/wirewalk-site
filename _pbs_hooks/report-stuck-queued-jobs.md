---
layout: script
title: "Report PBS jobs that have been queued for too long"
seo_title: "Report PBS jobs that have been queued for too long"
description: "PBS periodic server hook that finds jobs queued longer than a threshold and logs each with its scheduler comment, so stuck jobs are noticed."
summary: "Jobs that can never run, because of an impossible request or a limit nobody will lift, sit in the queue for months. A regular listing with the scheduler's own comment makes them easy to find and fix or delete."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: audit-notify
category_title: "Accounting, audit and notifications"
kind_label: "PBS periodic hook"
code_language: python
filename: "report-stuck-queued-jobs.py"
download: /assets/pbs-hooks/report-stuck-queued-jobs.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs jobs stuck in queue", "pbs job never runs", "pbs periodic hook", "pbs old queued jobs report"]
related:
  - { slug: report-long-down-nodes, title: "Send a daily digest of PBS nodes that stay down" }
  - { slug: log-queue-wait-at-run, title: "Log how long each PBS job waited before it ran" }
  - { slug: reject-oversized-chunks, title: "Reject PBS chunks larger than any node" }
  - { slug: log-submissions-as-json, title: "Log every PBS job submission as a JSON line" }
  - { slug: limit-queued-core-hours-per-user, title: "Limit the core-hours one user can have queued in PBS" }
---
{% raw %}
## What it does

- Walks the server's jobs once per run.
- Selects jobs in state Q whose queue time is older than MAX_QUEUED_DAYS.
- Writes one log line per job and a tab-separated report file with owner, age and comment.

## The script

[Download report-stuck-queued-jobs.py](/assets/pbs-hooks/report-stuck-queued-jobs.py){: .download-link} 56 lines, Python 3.

```python
# report-stuck-queued-jobs.py - Report PBS jobs that have been queued for too long
#
# Jobs that can never run, because of an impossible request or a limit nobody
# will lift, sit in the queue for months. A regular listing with the
# scheduler's own comment makes them easy to find and fix or delete.
#
# Hook event: periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Age at which a queued job is reported.
MAX_QUEUED_DAYS = 14
# Report rewritten on every run.
REPORT_FILE = '/var/spool/pbs/site/stuck_jobs.tsv'
# ------------------------------------------------------------ END CONFIG


def main(e):
    now = time.time()
    rows = []
    for job in pbs.server().jobs():
        if job.job_state != pbs.JOB_STATE_QUEUED or not job.qtime:
            continue
        age_days = (now - int(job.qtime)) / 86400.0
        if age_days >= MAX_QUEUED_DAYS:
            rows.append((age_days, str(job.id),
                         str(job.Job_Owner or "").split("@")[0],
                         str(job.queue) if job.queue else "",
                         str(job.comment or "")))
    rows.sort(reverse=True)
    try:
        with open(REPORT_FILE, "w") as fh:
            fh.write("days\tjob\towner\tqueue\tcomment\n")
            for r in rows:
                fh.write("%.1f\t%s\t%s\t%s\t%s\n" % r)
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "%s: cannot write report: %s" % (e.hook_name, exc))
    for r in rows:
        pbs.logmsg(pbs.LOG_DEBUG, "%s: job %s of %s queued %.1f days: %s"
                   % (e.hook_name, r[1], r[2], r[0], r[4]))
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
| `MAX_QUEUED_DAYS` | `14` | Age at which a queued job is reported. |
| `REPORT_FILE` | `/var/spool/pbs/site/stuck_jobs.tsv` | Report rewritten on every run. |

## Install

```
qmgr -c "create hook report_stuck_queued_jobs"
qmgr -c "set hook report_stuck_queued_jobs event = periodic"
qmgr -c "set hook report_stuck_queued_jobs freq = 3600"
qmgr -c "set hook report_stuck_queued_jobs alarm = 120"
qmgr -c "import hook report_stuck_queued_jobs application/x-python default report-stuck-queued-jobs.py"
qmgr -c "set hook report_stuck_queued_jobs enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 2 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Held and waiting jobs are not included; they are not running by the owner's choice.
- Confirm that your version lets a periodic server hook iterate pbs.server().jobs(); the event is documented for server housekeeping.

{% endraw %}
