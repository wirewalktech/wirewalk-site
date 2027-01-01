---
layout: script
title: "Reject PBS jobs that exceed the project's allocation"
seo_title: "Reject PBS jobs that exceed the project's allocation"
description: "PBS queuejob hook that computes a job's core-hour cost from cores and walltime and rejects it when the project's balance in a ledger file is too low."
summary: "Without a balance check, a project can queue far more work than it has hours for and only find out at the end of the quarter. This hook compares each job's maximum cost with the remaining balance at submission."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: accounting-projects
category_title: "Accounts and projects"
kind_label: "PBS queuejob hook"
code_language: python
filename: "check-allocation-balance.py"
download: /assets/pbs-hooks/check-allocation-balance.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs allocation check", "pbs core hours balance hook", "pbs reject job no allocation", "pbs project budget"]
related:
  - { slug: hold-job-when-allocation-exhausted, title: "Hold PBS jobs at run time when the allocation is spent" }
  - { slug: update-allocation-ledger, title: "Deduct used core-hours from a ledger when PBS jobs end" }
  - { slug: validate-account-from-file, title: "Check PBS account strings against a membership file" }
  - { slug: lock-account-after-submission, title: "Lock the PBS account and project after submission" }
  - { slug: default-project-from-group, title: "Set the PBS project from the user's Unix group" }
---
{% raw %}
## What it does

- Computes cost as total cores times walltime in hours.
- Reads the remaining core-hours for the job's account from a JSON ledger file.
- Rejects when the cost is above the balance, or when the account has no ledger entry and UNKNOWN_ACCOUNT_OK is False.

## The script

[Download check-allocation-balance.py](/assets/pbs-hooks/check-allocation-balance.py){: .download-link} 97 lines, Python 3.

```python
# check-allocation-balance.py - Reject PBS jobs that exceed the project's allocation
#
# Without a balance check, a project can queue far more work than it has hours
# for and only find out at the end of the quarter. This hook compares each
# job's maximum cost with the remaining balance at submission.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import pbs

# ---------------------------------------------------------------- CONFIG
# JSON object mapping account to remaining core-hours.
LEDGER_FILE = '/var/spool/pbs/site/allocations.json'
# Accept jobs whose account is not in the ledger.
UNKNOWN_ACCOUNT_OK = False
# Accept jobs when the ledger cannot be read.
FAIL_OPEN = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _chunks(job):
    """Return [(count, {resource: value}), ...] parsed from the select spec."""
    sel = _rl(job, "select")
    out = []
    if sel is None:
        return out
    for part in str(sel).split("+"):
        fields = part.split(":")
        count = 1
        if fields and fields[0].isdigit():
            count = int(fields.pop(0))
        out.append((count, dict(f.split("=", 1) for f in fields if "=" in f)))
    return out


def _total(job, name, per_chunk_default=0):
    """Job-wide total of an integer resource: from select when present,
    otherwise from the job-wide Resource_List value."""
    chunks = _chunks(job)
    if chunks:
        return sum(n * int(r.get(name, per_chunk_default)) for n, r in chunks)
    val = _rl(job, name)
    return int(val) if val is not None else 0


def _load_ledger():
    """Return {project: remaining core-hours} from the JSON ledger file."""
    try:
        with open(LEDGER_FILE) as fh:
            return json.load(fh)
    except (IOError, OSError, ValueError):
        return None


def main(e):
    job = e.job
    acct = str(job.Account_Name) if job.Account_Name else ""
    wt = _rl(job, "walltime")
    if not acct or wt is None:
        e.accept()  # other hooks require these; nothing to price here
    ledger = _load_ledger()
    if ledger is None:
        if FAIL_OPEN:
            e.accept()
        e.reject("Allocation data is unavailable; try again later.")
    if acct not in ledger:
        if UNKNOWN_ACCOUNT_OK:
            e.accept()
        e.reject("Account '%s' has no allocation." % acct)
    cost = (_total(job, "ncpus", 1) or 1) * int(wt) / 3600.0
    left = float(ledger[acct])
    if cost > left:
        e.reject("This job could use %.0f core-hours but account '%s' has %.0f "
                 "left. Request less time or fewer cores." % (cost, acct, left))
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
| `LEDGER_FILE` | `/var/spool/pbs/site/allocations.json` | JSON object mapping account to remaining core-hours. |
| `UNKNOWN_ACCOUNT_OK` | `False` | Accept jobs whose account is not in the ledger. |
| `FAIL_OPEN` | `True` | Accept jobs when the ledger cannot be read. |

## Install

```
qmgr -c "create hook check_allocation_balance"
qmgr -c "set hook check_allocation_balance event = queuejob"
qmgr -c "import hook check_allocation_balance application/x-python default check-allocation-balance.py"
qmgr -c "set hook check_allocation_balance enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The check prices each job on its own; many queued jobs can together exceed the balance. Pair it with the run-time hold hook.
- Something must keep the ledger current: the jobobit ledger hook in this collection, or an export from your allocation database.

{% endraw %}
