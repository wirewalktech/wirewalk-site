---
layout: script
title: "Lock the PBS account and project after submission"
seo_title: "Lock the PBS account and project after submission"
description: "PBS modifyjob hook that stops users changing Account_Name or project with qalter once a job is queued, so charges cannot be moved after the fact."
summary: "Checks on the account at submission mean little if qalter -A can swap it afterwards. This hook freezes the charging attributes for everyone except operators."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: accounting-projects
category_title: "Accounts and projects"
kind_label: "PBS modifyjob hook"
code_language: python
filename: "lock-account-after-submission.py"
download: /assets/pbs-hooks/lock-account-after-submission.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qalter account", "pbs lock job attributes", "pbs modifyjob hook", "pbs change project after submit"]
related:
  - { slug: require-account-string, title: "Require an account string on every PBS job" }
  - { slug: restrict-qalter-walltime-increase, title: "Stop users extending PBS walltime with qalter" }
  - { slug: audit-qalter-changes, title: "Audit every qalter change to PBS jobs" }
  - { slug: validate-account-from-file, title: "Check PBS account strings against a membership file" }
  - { slug: restrict-submit-hosts, title: "Allow PBS job submission only from login nodes" }
---
{% raw %}
## What it does

- Ignores requests from the server, scheduler, MoM and listed operators.
- Looks at whether the qalter request touches Account_Name or project.
- Rejects the request when the new value differs from the job's current one.

## The script

[Download lock-account-after-submission.py](/assets/pbs-hooks/lock-account-after-submission.py){: .download-link} 48 lines, Python 3.

```python
# lock-account-after-submission.py - Lock the PBS account and project after submission
#
# Checks on the account at submission mean little if qalter -A can swap it
# afterwards. This hook freezes the charging attributes for everyone except
# operators.
#
# Hook event: modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Users allowed to change the account or project.
OPERATORS = ['root']
# Attributes that cannot be changed after submission.
LOCKED = ['Account_Name', 'project']
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    for attr in LOCKED:
        new = getattr(e.job, attr)
        if new is None or str(new) == "":
            continue
        old = getattr(e.job_o, attr)
        if str(new) != str(old if old is not None else ""):
            e.reject("%s cannot be changed after submission (%s -> %s). Delete "
                     "and resubmit the job." % (attr, old, new))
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
| `OPERATORS` | `['root']` | Users allowed to change the account or project. |
| `LOCKED` | `['Account_Name', 'project']` | Attributes that cannot be changed after submission. |

## Install

```
qmgr -c "create hook lock_account_after_submission"
qmgr -c "set hook lock_account_after_submission event = modifyjob"
qmgr -c "import hook lock_account_after_submission application/x-python default lock-account-after-submission.py"
qmgr -c "set hook lock_account_after_submission enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
