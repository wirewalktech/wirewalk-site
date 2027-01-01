# block-direct-submission-to-execution-queues.py - Force PBS submissions through the routing queue
#
# When users submit straight to an execution queue they skip the routing rules
# that sort jobs by size and time. This hook closes that door while leaving
# listed queues open.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues users may submit to directly.
OPEN_QUEUES = ['workq', 'debug', 'interactive']
# Users who may submit anywhere.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    queue = _qname(e.job)
    if not queue or queue in OPEN_QUEUES or e.requestor in EXEMPT_USERS:
        e.accept()
    e.reject("Queue '%s' does not accept direct submissions. Submit to one of: "
             "%s" % (queue, ", ".join(OPEN_QUEUES)))


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
