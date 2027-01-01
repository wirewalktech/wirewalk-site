---
layout: script
title: "Deduct used core-hours from a ledger when PBS jobs end"
seo_title: "Deduct used core-hours from a ledger when PBS jobs end"
description: "PBS jobobit hook that subtracts each finished job's core-hours from its account's balance in a JSON ledger used by the allocation check hooks."
summary: "Balance checks are only as good as the balance they read. This hook keeps a simple ledger current by charging each job for the cores it held and the time it actually ran."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: accounting-projects
category_title: "Accounts and projects"
kind_label: "PBS jobobit hook"
code_language: python
filename: "update-allocation-ledger.py"
download: /assets/pbs-hooks/update-allocation-ledger.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs jobobit hook", "pbs charge core hours", "pbs allocation ledger", "pbs end of job accounting hook"]
related:
  - { slug: check-allocation-balance, title: "Reject PBS jobs that exceed the project's allocation" }
  - { slug: hold-job-when-allocation-exhausted, title: "Hold PBS jobs at run time when the allocation is spent" }
  - { slug: write-job-end-record, title: "Write a JSON record when each PBS job ends" }
  - { slug: lock-account-after-submission, title: "Lock the PBS account and project after submission" }
  - { slug: limit-queued-core-hours-per-user, title: "Limit the core-hours one user can have queued in PBS" }
---
{% raw %}
## What it does

- Reads the ended job's account, cores and used walltime.
- Loads the ledger, subtracts cores times hours from the account's balance, and writes it back through a temporary file and rename.
- Logs the charge to the server log; accounts not in the ledger are left alone.

## The script

[Download update-allocation-ledger.py](/assets/pbs-hooks/update-allocation-ledger.py){: .download-link} 74 lines, Python 3.

```python
# update-allocation-ledger.py - Deduct used core-hours from a ledger when PBS jobs end
#
# Balance checks are only as good as the balance they read. This hook keeps a
# simple ledger current by charging each job for the cores it held and the
# time it actually ran.
#
# Hook event: jobobit
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import os
import pbs

# ---------------------------------------------------------------- CONFIG
# JSON object mapping account to remaining core-hours.
LEDGER_FILE = '/var/spool/pbs/site/allocations.json'
# Charge jobs that ended with a non-zero exit status.
CHARGE_FAILED_JOBS = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _ru(job, name):
    try:
        return job.resources_used[name]
    except Exception:
        return None


def main(e):
    job = e.job
    acct = str(job.Account_Name) if job.Account_Name else ""
    used = _ru(job, "walltime")
    if not acct or used is None:
        e.accept()
    if not CHARGE_FAILED_JOBS and job.Exit_status not in (None, 0):
        e.accept()
    try:
        with open(LEDGER_FILE) as fh:
            ledger = json.load(fh)
    except (IOError, OSError, ValueError):
        pbs.logmsg(pbs.LOG_WARNING, "%s: cannot read %s" % (e.hook_name, LEDGER_FILE))
        e.accept()
    if acct not in ledger:
        e.accept()
    ncpus = _rl(job, "ncpus") or _ru(job, "ncpus") or 1
    charge = int(ncpus) * int(used) / 3600.0
    ledger[acct] = round(float(ledger[acct]) - charge, 3)
    tmp = LEDGER_FILE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(ledger, fh, indent=1, sort_keys=True)
    os.rename(tmp, LEDGER_FILE)
    pbs.logmsg(pbs.LOG_DEBUG, "%s: charged %.2f core-hours to %s for %s"
               % (e.hook_name, charge, acct, job.id))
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
| `CHARGE_FAILED_JOBS` | `True` | Charge jobs that ended with a non-zero exit status. |

## Install

```
qmgr -c "create hook update_allocation_ledger"
qmgr -c "set hook update_allocation_ledger event = jobobit"
qmgr -c "import hook update_allocation_ledger application/x-python default update-allocation-ledger.py"
qmgr -c "set hook update_allocation_ledger enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The jobobit event exists in current OpenPBS but not in older PBS Professional releases; check `qmgr -c 'list hook'` event names on your version.
- Treat the ledger as a convenience, not as the system of record: rebuild it from the accounting logs periodically.

{% endraw %}
