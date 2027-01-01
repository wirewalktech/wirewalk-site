# route-by-walltime.py - Route PBS jobs to short, medium or long queues
#
# Most users submit everything to the default queue, so short jobs wait behind
# long ones even when a short queue exists. This hook sorts jobs by walltime
# at submission.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Ordered list of [max walltime, queue].
TIERS = [['02:00:00', 'short'], ['24:00:00', 'medium'], ['168:00:00', 'long']]
# Queue name that means 'choose for me'.
ROUTING_QUEUE = 'workq'
# Queue for jobs with no walltime; they should get a short default there.
NO_WALLTIME_QUEUE = 'short'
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
    queue = _qname(job)
    if queue and queue != ROUTING_QUEUE:
        e.accept()
    wt = _rl(job, "walltime")
    target = NO_WALLTIME_QUEUE
    if wt is not None:
        target = None
        for limit, name in TIERS:
            if int(wt) <= int(pbs.duration(limit)):
                target = name
                break
        if target is None:
            e.reject("walltime %s is longer than any queue allows (%s)."
                     % (wt, TIERS[-1][0]))
    dest = pbs.server().queue(target)
    if dest is None:
        e.reject("queue '%s' does not exist; contact the administrators." % target)
    job.queue = dest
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
