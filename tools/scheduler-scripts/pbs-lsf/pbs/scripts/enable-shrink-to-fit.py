# enable-shrink-to-fit.py - Turn long PBS jobs into shrink-to-fit jobs
#
# Checkpointing jobs can use whatever time is free before a reservation or
# maintenance window, but only if they are submitted as shrink-to-fit. This
# hook converts jobs in opt-in queues automatically.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues whose jobs tolerate a shorter run (they checkpoint and restart).
STF_QUEUES = ['flex']
# min_walltime as a fraction of the requested walltime.
MIN_FRACTION = 0.25
# Never set min_walltime below this.
MIN_FLOOR_SECONDS = 1800
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    wt = _rl(job, "walltime")
    if _qname(job) not in STF_QUEUES or wt is None:
        e.accept()
    if _rl(job, "min_walltime") is not None or _rl(job, "max_walltime") is not None:
        e.accept()
    low = max(int(int(wt) * MIN_FRACTION), MIN_FLOOR_SECONDS)
    if low >= int(wt):
        e.accept()  # too short to be worth shrinking
    job.Resource_List["max_walltime"] = pbs.duration(int(wt))
    job.Resource_List["min_walltime"] = pbs.duration(low)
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
