---
layout: script
title: "Log every PBS job submission as a JSON line"
seo_title: "Log every PBS job submission as a JSON line"
description: "PBS queuejob hook that appends one JSON record per submission, with user, host, queue and requested resources, to a file your log pipeline can ingest."
summary: "The accounting log records jobs once they are queued, in a format that needs a parser, and says nothing about rejected submissions that came before. A JSON line per accepted submission is easy to ship to a log platform and to search."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: audit-notify
category_title: "Accounting, audit and notifications"
kind_label: "PBS queuejob hook"
code_language: python
filename: "log-submissions-as-json.py"
download: /assets/pbs-hooks/log-submissions-as-json.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs submission log json", "pbs audit job submissions", "pbs queuejob logging hook", "pbs who submitted what"]
related:
  - { slug: write-job-end-record, title: "Write a JSON record when each PBS job ends" }
  - { slug: audit-qalter-changes, title: "Audit every qalter change to PBS jobs" }
  - { slug: audit-qmgr-changes, title: "Audit qmgr configuration changes on the PBS server" }
  - { slug: log-node-state-changes, title: "Log PBS node state transitions" }
  - { slug: restrict-submit-hosts, title: "Allow PBS job submission only from login nodes" }
---
{% raw %}
## What it does

- Collects requestor, host, queue, job name, project, account and the resource list.
- Appends the record as one JSON line to LOG_FILE.
- Always accepts; a logging failure is written to the server log and does not block the job.

## The script

[Download log-submissions-as-json.py](/assets/pbs-hooks/log-submissions-as-json.py){: .download-link} 62 lines, Python 3.

```python
# log-submissions-as-json.py - Log every PBS job submission as a JSON line
#
# The accounting log records jobs once they are queued, in a format that needs
# a parser, and says nothing about rejected submissions that came before. A
# JSON line per accepted submission is easy to ship to a log platform and to
# search.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/submissions.jsonl'
# Also record the names (not values) of exported environment variables.
INCLUDE_ENV_NAMES = False
# ------------------------------------------------------------ END CONFIG


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def main(e):
    job = e.job
    record = {
        "ts": int(time.time()),
        "user": e.requestor,
        "host": e.requestor_host,
        "queue": str(job.queue) if job.queue else "",
        "name": str(job.Job_Name or ""),
        "project": str(job.project or ""),
        "account": str(job.Account_Name or ""),
        "interactive": bool(job.interactive),
        "array": str(job.array_indices_submitted or ""),
        "resources": dict((k, str(job.Resource_List[k]))
                          for k in job.Resource_List.keys()),
    }
    if INCLUDE_ENV_NAMES and job.Variable_List:
        record["env_names"] = sorted(job.Variable_List.keys())
    _append(LOG_FILE, record)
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
| `LOG_FILE` | `/var/spool/pbs/site/submissions.jsonl` | File to append to, on the server host. |
| `INCLUDE_ENV_NAMES` | `False` | Also record the names (not values) of exported environment variables. |

## Install

```
qmgr -c "create hook log_submissions_as_json"
qmgr -c "set hook log_submissions_as_json event = queuejob"
qmgr -c "set hook log_submissions_as_json order = 900"
qmgr -c "import hook log_submissions_as_json application/x-python default log-submissions-as-json.py"
qmgr -c "set hook log_submissions_as_json enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 2 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Give the hook a high order number so it runs after the hooks that reject or modify jobs and records what was actually accepted.
- The job ID is not known yet in a queuejob hook; join on user, name and timestamp, or use the accounting Q record for the ID.

{% endraw %}
