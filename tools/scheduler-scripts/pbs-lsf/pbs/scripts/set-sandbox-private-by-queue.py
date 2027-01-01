# set-sandbox-private-by-queue.py - Run PBS jobs in a private sandbox per queue
#
# Jobs that run in the home directory leave temporary files behind and collide
# with each other. In queues meant for throwaway work, a private sandbox gives
# every job its own staging and execution directory.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues whose jobs get sandbox=PRIVATE.
PRIVATE_QUEUES = ['ci', 'scavenger']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    if _qname(job) in PRIVATE_QUEUES and not job.sandbox:
        job.sandbox = "PRIVATE"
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
