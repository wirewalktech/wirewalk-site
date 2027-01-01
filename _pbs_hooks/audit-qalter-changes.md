---
layout: script
title: "Audit every qalter change to PBS jobs"
seo_title: "Audit every qalter change to PBS jobs"
description: "PBS modifyjob hook that logs who changed which job attribute from what to what, as JSON lines, for every qalter that reaches the server."
summary: "When a job's limits or account change after submission, the accounting log tells you that an alter happened but not clearly who asked for what. This hook writes old and new values side by side."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: audit-notify
category_title: "Accounting, audit and notifications"
kind_label: "PBS modifyjob hook"
code_language: python
filename: "audit-qalter-changes.py"
download: /assets/pbs-hooks/audit-qalter-changes.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qalter audit", "pbs who changed job", "pbs modifyjob logging", "pbs job attribute change history"]
related:
  - { slug: log-submissions-as-json, title: "Log every PBS job submission as a JSON line" }
  - { slug: audit-qmgr-changes, title: "Audit qmgr configuration changes on the PBS server" }
  - { slug: restrict-qalter-walltime-increase, title: "Stop users extending PBS walltime with qalter" }
  - { slug: log-node-state-changes, title: "Log PBS node state transitions" }
---
{% raw %}
## What it does

- Skips changes made by the scheduler and MoM unless LOG_SYSTEM is True.
- Compares each watched attribute and each resource in the request with the job's current value.
- Appends one JSON line listing the differences.

## The script

[Download audit-qalter-changes.py](/assets/pbs-hooks/audit-qalter-changes.py){: .download-link} 75 lines, Python 3.

```python
# audit-qalter-changes.py - Audit every qalter change to PBS jobs
#
# When a job's limits or account change after submission, the accounting log
# tells you that an alter happened but not clearly who asked for what. This
# hook writes old and new values side by side.
#
# Hook event: modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/qalter_audit.jsonl'
# Job attributes to compare.
WATCHED = ['Account_Name',
 'project',
 'Priority',
 'Hold_Types',
 'Execution_Time',
 'Job_Name',
 'Mail_Users',
 'depend']
# Also log changes requested by the server, scheduler and MoM.
LOG_SYSTEM = False
# ------------------------------------------------------------ END CONFIG


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) and not LOG_SYSTEM:
        e.accept()
    new, old = e.job, e.job_o
    changes = {}
    for attr in WATCHED:
        val = getattr(new, attr)
        if val is not None and str(val) != str(getattr(old, attr)):
            changes[attr] = [str(getattr(old, attr)), str(val)]
    for res in new.Resource_List.keys():
        before = old.Resource_List[res]
        after = new.Resource_List[res]
        if str(before) != str(after):
            changes["Resource_List." + res] = [str(before), str(after)]
    if changes:
        _append(LOG_FILE, {"ts": int(time.time()), "job": str(old.id),
                           "by": e.requestor, "from_host": e.requestor_host,
                           "owner": str(old.Job_Owner or ""), "changes": changes})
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
| `LOG_FILE` | `/var/spool/pbs/site/qalter_audit.jsonl` | File to append to, on the server host. |
| `WATCHED` | `['Account_Name', 'project', 'Priority', 'Hold_Types', 'Exec…` | Job attributes to compare. |
| `LOG_SYSTEM` | `False` | Also log changes requested by the server, scheduler and MoM. |

## Install

```
qmgr -c "create hook audit_qalter_changes"
qmgr -c "set hook audit_qalter_changes event = modifyjob"
qmgr -c "set hook audit_qalter_changes order = 900"
qmgr -c "import hook audit_qalter_changes application/x-python default audit-qalter-changes.py"
qmgr -c "set hook audit_qalter_changes enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The record is written when the request passes this hook; a later hook or the server can still refuse the change. Order it last.

{% endraw %}
