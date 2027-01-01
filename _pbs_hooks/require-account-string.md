---
layout: script
title: "Require an account string on every PBS job"
seo_title: "Require an account string on every PBS job"
description: "PBS queuejob hook that rejects jobs submitted without qsub -A, and checks the account string against a format, so every job can be charged."
summary: "Usage that is not tagged with an account cannot be billed or reported. This hook makes the account string mandatory and checks that it looks like one of yours."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: accounting-projects
category_title: "Accounts and projects"
kind_label: "PBS queuejob hook"
code_language: python
filename: "require-account-string.py"
download: /assets/pbs-hooks/require-account-string.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs require account", "pbs qsub -A mandatory", "pbs account_name hook", "pbs job accounting enforce"]
related:
  - { slug: validate-account-from-file, title: "Check PBS account strings against a membership file" }
  - { slug: require-project, title: "Require a project on every PBS job" }
  - { slug: lock-account-after-submission, title: "Lock the PBS account and project after submission" }
  - { slug: check-allocation-balance, title: "Reject PBS jobs that exceed the project's allocation" }
  - { slug: core-hours-by-account, title: "Report PBS core-hours by account from accounting logs" }
---
{% raw %}
## What it does

- Reads Account_Name from the submitted job.
- Rejects if it is missing or does not match ACCOUNT_PATTERN.
- Skips exempt users and queues.

## The script

[Download require-account-string.py](/assets/pbs-hooks/require-account-string.py){: .download-link} 49 lines, Python 3.

```python
# require-account-string.py - Require an account string on every PBS job
#
# Usage that is not tagged with an account cannot be billed or reported. This
# hook makes the account string mandatory and checks that it looks like one of
# yours.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Regular expression a valid account string must match.
ACCOUNT_PATTERN = '^[a-z]+[0-9]{3,6}$'
# Queues that do not need an account.
EXEMPT_QUEUES = ['debug']
# Users that do not need an account.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    if e.requestor in EXEMPT_USERS or _qname(job) in EXEMPT_QUEUES:
        e.accept()
    acct = str(job.Account_Name) if job.Account_Name else ""
    if not acct:
        e.reject("No account given. Submit with: qsub -A <account> ...")
    if not re.match(ACCOUNT_PATTERN, acct):
        e.reject("Account '%s' is not a valid account string." % acct)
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
| `ACCOUNT_PATTERN` | `^[a-z]+[0-9]{3,6}$` | Regular expression a valid account string must match. |
| `EXEMPT_QUEUES` | `['debug']` | Queues that do not need an account. |
| `EXEMPT_USERS` | `['root']` | Users that do not need an account. |

## Install

```
qmgr -c "create hook require_account_string"
qmgr -c "set hook require_account_string event = queuejob"
qmgr -c "import hook require_account_string application/x-python default require-account-string.py"
qmgr -c "set hook require_account_string enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
