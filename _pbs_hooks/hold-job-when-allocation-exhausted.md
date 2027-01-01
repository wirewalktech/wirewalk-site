---
layout: script
title: "Hold PBS jobs at run time when the allocation is spent"
seo_title: "Hold PBS jobs at run time when the allocation is spent"
description: "PBS runjob hook that checks the account's remaining core-hours just before a job starts and places a system hold on it if the balance is gone."
summary: "A balance check at submission is stale by the time a job reaches the front of the queue. This hook repeats the check at the moment the scheduler tries to run the job and holds it instead of letting it start."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: accounting-projects
category_title: "Accounts and projects"
kind_label: "PBS runjob hook"
code_language: python
filename: "hold-job-when-allocation-exhausted.py"
download: /assets/pbs-hooks/hold-job-when-allocation-exhausted.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs runjob hook hold", "pbs allocation exhausted hold job", "pbs system hold hook", "pbs stop jobs over budget"]
related:
  - { slug: check-allocation-balance, title: "Reject PBS jobs that exceed the project's allocation" }
  - { slug: update-allocation-ledger, title: "Deduct used core-hours from a ledger when PBS jobs end" }
  - { slug: hold-jobs-crossing-maintenance, title: "Keep PBS jobs from running into a maintenance window" }
  - { slug: lock-account-after-submission, title: "Lock the PBS account and project after submission" }
  - { slug: set-omp-threads-at-launch, title: "Set OMP_NUM_THREADS from the PBS allocation" }
---
{% raw %}
## What it does

- Reads the job's account, total cores and walltime.
- Compares the cost with the account's balance in the JSON ledger.
- If the balance is too low, sets a system hold on the job and rejects the run request so the scheduler moves on.

## The script

[Download hold-job-when-allocation-exhausted.py](/assets/pbs-hooks/hold-job-when-allocation-exhausted.py){: .download-link} 88 lines, Python 3.

```python
# hold-job-when-allocation-exhausted.py - Hold PBS jobs at run time when the allocation is spent
#
# A balance check at submission is stale by the time a job reaches the front
# of the queue. This hook repeats the check at the moment the scheduler tries
# to run the job and holds it instead of letting it start.
#
# Hook event: runjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import pbs

# ---------------------------------------------------------------- CONFIG
# JSON object mapping account to remaining core-hours.
LEDGER_FILE = '/var/spool/pbs/site/allocations.json'
# Jobs may start while the balance after the job stays above this value.
MIN_BALANCE = 0.0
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
    ledger = _load_ledger()
    if not acct or wt is None or ledger is None or acct not in ledger:
        e.accept()
    cost = (_total(job, "ncpus", 1) or 1) * int(wt) / 3600.0
    if float(ledger[acct]) - cost < MIN_BALANCE:
        # A hold keeps the scheduler from retrying this job every cycle.
        job.Hold_Types = pbs.hold_types("s")
        e.reject("account %s has %.0f core-hours left, job needs up to %.0f; "
                 "job held" % (acct, float(ledger[acct]), cost))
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
| `MIN_BALANCE` | `0.0` | Jobs may start while the balance after the job stays above this value. |

## Install

```
qmgr -c "create hook hold_job_when_allocation_exhausted"
qmgr -c "set hook hold_job_when_allocation_exhausted event = runjob"
qmgr -c "import hook hold_job_when_allocation_exhausted application/x-python default hold-job-when-allocation-exhausted.py"
qmgr -c "set hook hold_job_when_allocation_exhausted enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Held jobs need someone to release them (qrls -h s) once the allocation is topped up; nothing here does that automatically.
- A runjob hook adds work to every job start. Keep the ledger on local disk.

{% endraw %}
