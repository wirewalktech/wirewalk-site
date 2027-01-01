# submission-freeze-switch.py - Freeze PBS job submission with a flag file
#
# During a filesystem outage or an upgrade you want to stop new jobs arriving
# without stopping the server or editing every queue. Touching one file turns
# submissions off, and its contents tell users why.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Submissions are refused while this file exists.
FLAG_FILE = '/var/spool/pbs/site/NOSUBMIT'
# Message used when the flag file is empty.
DEFAULT_MESSAGE = 'Job submission is temporarily disabled for maintenance.'
# Users who can still submit.
EXEMPT_USERS = ['root']
# Queues that stay open.
EXEMPT_QUEUES = ['maint']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    if not os.path.exists(FLAG_FILE):
        e.accept()
    if e.requestor in EXEMPT_USERS or _qname(e.job) in EXEMPT_QUEUES:
        e.accept()
    message = DEFAULT_MESSAGE
    try:
        with open(FLAG_FILE) as fh:
            first = fh.readline().strip()
            if first:
                message = first
    except (IOError, OSError):
        pass
    e.reject(message)


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
