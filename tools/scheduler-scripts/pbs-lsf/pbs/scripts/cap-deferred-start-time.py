# cap-deferred-start-time.py - Limit how far ahead PBS jobs can be deferred
#
# Jobs parked months ahead with qsub -a count against queue limits, survive
# maintenance in odd states and are usually forgotten. This hook limits the
# deferral window.
#
# Hook event: queuejob,modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Furthest a job may be deferred with qsub -a or qalter -a.
MAX_DEFER_DAYS = 14
# Users that are never rejected.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in EXEMPT_USERS:
        e.accept()
    when = e.job.Execution_Time
    if not when:
        e.accept()
    horizon = time.time() + MAX_DEFER_DAYS * 86400
    if int(when) > horizon:
        e.reject("Start time is more than %d days ahead. Resubmit closer to the "
                 "date." % MAX_DEFER_DAYS)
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
