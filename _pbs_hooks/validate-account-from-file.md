---
layout: script
title: "Check PBS account strings against a membership file"
seo_title: "Check PBS account strings against a membership file"
description: "PBS queuejob hook that accepts a job only if the submitter is listed as a member of the account named with qsub -A in a flat file you maintain."
summary: "A format check does not stop users charging work to someone else's account. This hook checks membership against a file exported from your allocation system, and fills in the account when the user has exactly one."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: accounting-projects
category_title: "Accounts and projects"
kind_label: "PBS queuejob hook"
code_language: python
filename: "validate-account-from-file.py"
download: /assets/pbs-hooks/validate-account-from-file.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs validate account", "pbs account membership hook", "pbs charge wrong account", "pbs allocation account check"]
related:
  - { slug: require-account-string, title: "Require an account string on every PBS job" }
  - { slug: check-allocation-balance, title: "Reject PBS jobs that exceed the project's allocation" }
  - { slug: default-project-from-group, title: "Set the PBS project from the user's Unix group" }
  - { slug: require-project, title: "Require a project on every PBS job" }
  - { slug: recheck-limits-on-qmove, title: "Re-check walltime and size limits on PBS qmove" }
---
{% raw %}
## What it does

- Loads the membership file: one line per account, followed by its users.
- If the job names an account, rejects unless the requestor is a member.
- If no account is named and the user belongs to exactly one, sets it; otherwise asks the user to choose.

## The script

[Download validate-account-from-file.py](/assets/pbs-hooks/validate-account-from-file.py){: .download-link} 66 lines, Python 3.

```python
# validate-account-from-file.py - Check PBS account strings against a membership file
#
# A format check does not stop users charging work to someone else's account.
# This hook checks membership against a file exported from your allocation
# system, and fills in the account when the user has exactly one.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Text file: 'account: user1 user2 ...' per line, # for comments.
MEMBERSHIP_FILE = '/var/spool/pbs/site/account_members'
# Accept jobs when the file cannot be read (True) or reject them (False).
FAIL_OPEN = True
# ------------------------------------------------------------ END CONFIG


def _load():
    table = {}
    with open(MEMBERSHIP_FILE) as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if ":" in line:
                acct, users = line.split(":", 1)
                table[acct.strip()] = set(users.split())
    return table


def main(e):
    job = e.job
    try:
        table = _load()
    except (IOError, OSError):
        if FAIL_OPEN:
            pbs.logmsg(pbs.LOG_WARNING, "%s: cannot read %s" % (e.hook_name, MEMBERSHIP_FILE))
            e.accept()
        e.reject("Account membership data is unavailable; try again later.")
    user = e.requestor
    mine = sorted(a for a, users in table.items() if user in users)
    acct = str(job.Account_Name) if job.Account_Name else ""
    if acct:
        if acct not in mine:
            e.reject("You are not a member of account '%s'. Your accounts: %s"
                     % (acct, ", ".join(mine) or "none"))
        e.accept()
    if len(mine) == 1:
        job.Account_Name = mine[0]
        e.accept()
    if not mine:
        e.reject("You do not belong to any account; contact the administrators.")
    e.reject("You belong to several accounts (%s). Choose one with qsub -A."
             % ", ".join(mine))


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
| `MEMBERSHIP_FILE` | `/var/spool/pbs/site/account_members` | Text file: 'account: user1 user2 ...' per line, # for comments. |
| `FAIL_OPEN` | `True` | Accept jobs when the file cannot be read (True) or reject them (False). |

## Install

```
qmgr -c "create hook validate_account_from_file"
qmgr -c "set hook validate_account_from_file event = queuejob"
qmgr -c "import hook validate_account_from_file application/x-python default validate-account-from-file.py"
qmgr -c "set hook validate_account_from_file enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 5 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The file is read on every submission. Keep it small and on local disk of the server host, and replace it atomically (write then rename).

{% endraw %}
