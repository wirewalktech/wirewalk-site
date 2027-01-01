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
