# block-arrays-in-queues.py - Block job arrays in selected PBS queues
#
# Debug and interactive queues promise a fast start for one small job per
# person. A job array there takes every slot and removes that promise for
# everyone else.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues that do not accept job arrays.
NO_ARRAY_QUEUES = ['debug', 'interactive', 'viz']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    queue = _qname(job)
    if job.array_indices_submitted and queue in NO_ARRAY_QUEUES:
        e.reject("Job arrays are not accepted in queue '%s'." % queue)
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
