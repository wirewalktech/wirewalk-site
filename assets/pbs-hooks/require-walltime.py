# require-walltime.py - Require a walltime on every PBS job
#
# Jobs without a walltime get the queue or server default, which is usually
# far too long and defeats backfill. This hook makes users state how long the
# job needs.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues where a missing walltime is allowed (they should have
# resources_default.walltime set).
EXEMPT_QUEUES = ['interactive']
# Users that are never rejected.
EXEMPT_USERS = ['root']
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
    if e.requestor in EXEMPT_USERS or _qname(job) in EXEMPT_QUEUES:
        e.accept()
    if _rl(job, "walltime") is None:
        e.reject("No walltime requested. Add one, for example: "
                 "qsub -l walltime=02:00:00 ...")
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
