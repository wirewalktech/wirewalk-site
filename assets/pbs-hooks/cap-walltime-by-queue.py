# cap-walltime-by-queue.py - Cap PBS job walltime per queue
#
# The built-in resources_max.walltime check gives users a terse error and no
# hint about which queue would accept the job. This hook enforces the same
# kind of cap with a readable message and a table you keep in one place.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Longest walltime allowed per queue, as HH:MM:SS.
MAX_WALLTIME = {'debug': '00:30:00', 'workq': '48:00:00', 'long': '168:00:00'}
# Limit for queues not listed, including jobs submitted without -q.
DEFAULT_MAX = '48:00:00'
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
    wt = _rl(job, "walltime")
    if wt is None or e.requestor in EXEMPT_USERS:
        e.accept()
    queue = _qname(job)
    limit = pbs.duration(MAX_WALLTIME.get(queue, DEFAULT_MAX))
    if int(wt) > int(limit):
        longest = max(MAX_WALLTIME, key=lambda q: int(pbs.duration(MAX_WALLTIME[q])))
        e.reject("walltime %s exceeds the %s limit for queue '%s'. The longest "
                 "queue is '%s' (%s)." % (wt, limit, queue or "default", longest,
                                          MAX_WALLTIME[longest]))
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
