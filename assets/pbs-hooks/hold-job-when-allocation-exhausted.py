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
