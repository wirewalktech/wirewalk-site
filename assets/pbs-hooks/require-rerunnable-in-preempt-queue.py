# require-rerunnable-in-preempt-queue.py - Require rerunnable jobs in a preemptible PBS queue
#
# A low-priority queue that is preempted by requeue only works if its jobs can
# be rerun. A job submitted with -r n is killed instead of requeued, which
# surprises the user and wastes the run.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues whose jobs are preempted by requeue.
PREEMPTIBLE_QUEUES = ['scavenger', 'low']
# Set Rerunable=True on the job instead of rejecting.
FORCE = False
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    queue = _qname(job)
    if queue not in PREEMPTIBLE_QUEUES:
        e.accept()
    if job.interactive:
        e.reject("Queue '%s' is preemptible; interactive jobs cannot be requeued "
                 "and are not accepted there." % queue)
    rerun = job.Rerunable
    if rerun is not None and str(rerun) in ("0", "False", "false", "n"):
        if FORCE:
            job.Rerunable = True
            e.accept()
        e.reject("Queue '%s' is preemptible: jobs must be rerunnable. Remove "
                 "'-r n' and make the job restart-safe." % queue)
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
