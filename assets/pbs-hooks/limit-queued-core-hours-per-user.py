# limit-queued-core-hours-per-user.py - Limit the core-hours one user can have queued in PBS
#
# Job-count limits treat a one-core test and a thousand-core week the same.
# This hook limits the queued work itself, which is what distorts start-time
# estimates and fairshare.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Most queued core-hours per user, including the job being submitted.
MAX_QUEUED_CORE_HOURS = 500000
# Hours to assume for jobs without a walltime.
ASSUMED_WALLTIME_HOURS = 24
# Users not subject to the limit.
EXEMPT_USERS = ['root']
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


def _cost(job):
    wt = _rl(job, "walltime")
    hours = int(wt) / 3600.0 if wt is not None else ASSUMED_WALLTIME_HOURS
    return (_total(job, "ncpus", 1) or 1) * hours


def main(e):
    user = e.requestor
    if user in EXEMPT_USERS:
        e.accept()
    total = _cost(e.job)
    for other in pbs.server().jobs():
        if str(other.Job_Owner or "").split("@")[0] != user:
            continue
        if other.job_state in (pbs.JOB_STATE_QUEUED, pbs.JOB_STATE_HELD,
                               pbs.JOB_STATE_WAITING):
            total += _cost(other)
    if total > MAX_QUEUED_CORE_HOURS:
        e.reject("You would have %.0f core-hours queued; the limit is %d. Wait "
                 "for some jobs to start." % (total, MAX_QUEUED_CORE_HOURS))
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
