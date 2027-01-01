---
layout: script
title: "Audit qmgr configuration changes on the PBS server"
seo_title: "Audit qmgr configuration changes on the PBS server"
description: "PBS management hook that logs each qmgr create, delete, set and unset with the requestor, object and new values, as JSON lines for change tracking."
summary: "A queue limit changes and nobody remembers who did it or what it was before. This hook records every configuration command the server processes, so changes can be traced and reviewed."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: audit-notify
category_title: "Accounting, audit and notifications"
kind_label: "PBS management hook"
code_language: python
filename: "audit-qmgr-changes.py"
download: /assets/pbs-hooks/audit-qmgr-changes.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qmgr audit log", "pbs management hook", "pbs who changed queue settings", "pbs configuration change tracking"]
related:
  - { slug: audit-qalter-changes, title: "Audit every qalter change to PBS jobs" }
  - { slug: log-node-state-changes, title: "Log PBS node state transitions" }
  - { slug: log-submissions-as-json, title: "Log every PBS job submission as a JSON line" }
  - { slug: write-job-end-record, title: "Write a JSON record when each PBS job ends" }
---
{% raw %}
## What it does

- Receives the management event for each qmgr operation.
- Records the command, object type, object name, requestor and the attribute list.
- Appends the record to LOG_FILE and skips read-only commands such as list and print.

## The script

[Download audit-qmgr-changes.py](/assets/pbs-hooks/audit-qmgr-changes.py){: .download-link} 57 lines, Python 3.

```python
# audit-qmgr-changes.py - Audit qmgr configuration changes on the PBS server
#
# A queue limit changes and nobody remembers who did it or what it was before.
# This hook records every configuration command the server processes, so
# changes can be traced and reviewed.
#
# Hook event: management
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/qmgr_audit.jsonl'
# Commands not worth recording.
SKIP_COMMANDS = ['MGR_CMD_LIST', 'MGR_CMD_PRINT']
# ------------------------------------------------------------ END CONFIG


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def main(e):
    m = e.management
    cmd = pbs.REVERSE_MGR_CMDS.get(m.cmd, str(m.cmd))
    if cmd in SKIP_COMMANDS:
        e.accept()
    attrs = []
    for a in m.attribs or []:
        name = a.name if not a.resource else "%s.%s" % (a.name, a.resource)
        attrs.append({"name": name, "value": str(a.value),
                      "op": pbs.REVERSE_BATCH_OPS.get(a.op, str(a.op))})
    _append(LOG_FILE, {
        "ts": int(time.time()), "by": e.requestor, "from_host": e.requestor_host,
        "cmd": cmd, "objtype": pbs.REVERSE_MGR_OBJS.get(m.objtype, str(m.objtype)),
        "objname": str(m.objname), "reply_code": m.reply_code, "attribs": attrs})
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
| `LOG_FILE` | `/var/spool/pbs/site/qmgr_audit.jsonl` | File to append to, on the server host. |
| `SKIP_COMMANDS` | `['MGR_CMD_LIST', 'MGR_CMD_PRINT']` | Commands not worth recording. |

## Install

```
qmgr -c "create hook audit_qmgr_changes"
qmgr -c "set hook audit_qmgr_changes event = management"
qmgr -c "import hook audit_qmgr_changes application/x-python default audit-qmgr-changes.py"
qmgr -c "set hook audit_qmgr_changes enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 2 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The management event is part of current OpenPBS; PBS Professional releases before it was added will refuse to create the hook.
- The event fires after the server has processed the request, so reply_code tells you whether the change was applied.

{% endraw %}
