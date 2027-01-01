# log-queue-wait-at-run.py - Log how long each PBS job waited before it ran
#
# Wait time is the number users care about most and the one the scheduler does
# not report directly. This hook records it at the moment of each start, by
# queue and job size, so you can chart it.
#
# Hook event: runjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/queue_wait.jsonl'
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def main(e):
    job = e.job
    now = int(time.time())
    qtime = int(job.qtime) if job.qtime else now
    wt = _rl(job, "walltime")
    _append(LOG_FILE, {
        "ts": now, "job": str(job.id),
        "owner": str(job.Job_Owner or "").split("@")[0],
        "queue": str(job.queue) if job.queue else "",
        "ncpus": int(_rl(job, "ncpus") or 0),
        "walltime_s": int(wt) if wt is not None else None,
        "wait_s": max(now - qtime, 0), "run_count": int(job.run_count or 0)})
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
