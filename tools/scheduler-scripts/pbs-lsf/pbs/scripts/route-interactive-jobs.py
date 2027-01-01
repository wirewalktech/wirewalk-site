# route-interactive-jobs.py - Route interactive PBS jobs to the interactive queue
#
# Interactive sessions need to start within seconds, which only works on a
# small pool kept free of batch work. This hook steers qsub -I there and keeps
# batch jobs out.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queue for qsub -I sessions.
INTERACTIVE_QUEUE = 'interactive'
# Other queues where interactive jobs are accepted.
ALSO_ALLOWED = ['debug', 'interactive-gpu']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    queue = _qname(job)
    if job.interactive:
        if not queue:
            dest = pbs.server().queue(INTERACTIVE_QUEUE)
            if dest is None:
                e.reject("queue '%s' does not exist." % INTERACTIVE_QUEUE)
            job.queue = dest
        elif queue != INTERACTIVE_QUEUE and queue not in ALSO_ALLOWED:
            e.reject("Interactive jobs are not accepted in queue '%s'. Use "
                     "qsub -I -q %s." % (queue, INTERACTIVE_QUEUE))
    elif queue == INTERACTIVE_QUEUE:
        e.reject("Queue '%s' is for interactive sessions (qsub -I) only."
                 % INTERACTIVE_QUEUE)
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
