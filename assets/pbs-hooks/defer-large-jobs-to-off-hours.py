# defer-large-jobs-to-off-hours.py - Start large PBS jobs only outside business hours
#
# Draining nodes for one huge job during the day leaves the cluster idle just
# when interactive and short work is busiest. This hook lets the scheduler
# start big jobs only at night and on weekends.
#
# Hook event: runjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Jobs with more cores than this are deferred.
BIG_JOB_CORES = 2048
# Start of the busy window, local time, 24h.
BUSY_START_HOUR = 8
# End of the busy window.
BUSY_END_HOUR = 18
# Days the window applies to, Monday=0.
BUSY_WEEKDAYS = [0, 1, 2, 3, 4]
# Queues that are never deferred.
EXEMPT_QUEUES = ['priority']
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


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue in EXEMPT_QUEUES or _total(job, "ncpus", 1) <= BIG_JOB_CORES:
        e.accept()
    now = time.time()
    lt = time.localtime(now)
    if lt.tm_wday not in BUSY_WEEKDAYS or \
            not BUSY_START_HOUR <= lt.tm_hour < BUSY_END_HOUR:
        e.accept()
    start = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, BUSY_END_HOUR,
                         0, 0, 0, 0, -1))
    job.Execution_Time = int(start)
    e.reject("large job deferred until %02d:00 (more than %d cores during "
             "business hours)" % (BUSY_END_HOUR, BIG_JOB_CORES))


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
