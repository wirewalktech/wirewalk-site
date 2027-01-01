# default-walltime-by-queue.py - Set a default PBS walltime per queue
#
# Without a walltime the scheduler assumes the queue maximum, which blocks
# backfill around the job. This hook assigns a short, per-queue default and
# logs that it did so.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Default walltime per queue.
DEFAULTS = {'debug': '00:15:00', 'workq': '01:00:00', 'long': '24:00:00'}
# Default for queues not listed and for jobs submitted without -q.
FALLBACK = '01:00:00'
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
    if _rl(job, "walltime") is not None:
        e.accept()
    value = DEFAULTS.get(_qname(job), FALLBACK)
    job.Resource_List["walltime"] = pbs.duration(value)
    pbs.logmsg(pbs.LOG_DEBUG, "%s: set walltime=%s for %s"
               % (e.hook_name, value, e.requestor))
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
