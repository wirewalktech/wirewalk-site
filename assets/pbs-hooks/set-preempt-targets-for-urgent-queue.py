# set-preempt-targets-for-urgent-queue.py - Limit which PBS jobs an urgent queue may preempt
#
# By default a high-priority job may preempt any lower-priority job, including
# long production runs. Setting preempt_targets per job restricts the victims
# to queues that were designed to be interrupted.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# preempt_targets value per submission queue.
TARGETS = {'urgent': 'queue=scavenger,queue=low'}
# Reject user-supplied preempt_targets in other queues.
STRIP_ELSEWHERE = True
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
    if queue in TARGETS:
        job.Resource_List["preempt_targets"] = TARGETS[queue]
        e.accept()
    if STRIP_ELSEWHERE and _rl(job, "preempt_targets") is not None:
        e.reject("preempt_targets can only be used in queue(s): %s"
                 % ", ".join(sorted(TARGETS)))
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
