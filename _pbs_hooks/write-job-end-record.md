---
layout: script
title: "Write a JSON record when each PBS job ends"
seo_title: "Write a JSON record when each PBS job ends"
description: "PBS jobobit hook that appends one JSON line per finished job with owner, queue, exit status, requested and used resources, ready for a log pipeline."
summary: "The accounting E record holds everything about a finished job but in a key=value format with its own quoting rules. This hook writes the same facts as JSON at the moment the job ends, so dashboards need no custom parser."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: audit-notify
category_title: "Accounting, audit and notifications"
kind_label: "PBS jobobit hook"
code_language: python
filename: "write-job-end-record.py"
download: /assets/pbs-hooks/write-job-end-record.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job end json", "pbs jobobit hook", "pbs accounting to elasticsearch", "pbs finished job record"]
related:
  - { slug: log-submissions-as-json, title: "Log every PBS job submission as a JSON line" }
  - { slug: update-allocation-ledger, title: "Deduct used core-hours from a ledger when PBS jobs end" }
  - { slug: mail-admin-on-abnormal-job-exit, title: "Mail admins when PBS jobs end with system-level errors" }
  - { slug: log-queue-wait-at-run, title: "Log how long each PBS job waited before it ran" }
  - { slug: remove-job-scratch-dir, title: "Remove the per-job scratch directory when a PBS job ends" }
---
{% raw %}
## What it does

- Fires on the server when a job's obituary is processed.
- Collects identity, queue, exit status, run count, exec_host and both resource lists.
- Appends one JSON line to LOG_FILE.

## The script

[Download write-job-end-record.py](/assets/pbs-hooks/write-job-end-record.py){: .download-link} 59 lines, Python 3.

```python
# write-job-end-record.py - Write a JSON record when each PBS job ends
#
# The accounting E record holds everything about a finished job but in a
# key=value format with its own quoting rules. This hook writes the same facts
# as JSON at the moment the job ends, so dashboards need no custom parser.
#
# Hook event: jobobit
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/job_end.jsonl'
# ------------------------------------------------------------ END CONFIG


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def _res(holder):
    out = {}
    for k in holder.keys():
        out[k] = str(holder[k])
    return out


def main(e):
    job = e.job
    _append(LOG_FILE, {
        "ts": int(time.time()), "job": str(job.id),
        "owner": str(job.Job_Owner or "").split("@")[0],
        "queue": str(job.queue) if job.queue else "",
        "name": str(job.Job_Name or ""), "project": str(job.project or ""),
        "account": str(job.Account_Name or ""),
        "exit_status": job.Exit_status, "run_count": job.run_count,
        "exec_host": str(job.exec_host or ""),
        "requested": _res(job.Resource_List), "used": _res(job.resources_used)})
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
| `LOG_FILE` | `/var/spool/pbs/site/job_end.jsonl` | File to append to, on the server host. |

## Install

```
qmgr -c "create hook write_job_end_record"
qmgr -c "set hook write_job_end_record event = jobobit"
qmgr -c "import hook write_job_end_record application/x-python default write-job-end-record.py"
qmgr -c "set hook write_job_end_record enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 2 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The jobobit event is part of current OpenPBS and is not available in older PBS Professional releases; there, parse the accounting log instead.

{% endraw %}
