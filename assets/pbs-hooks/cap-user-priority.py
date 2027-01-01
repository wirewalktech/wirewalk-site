# cap-user-priority.py - Cap the priority users can give their own PBS jobs
#
# If the job sort formula includes job priority, any user can jump the queue
# with qsub -p 1023. This hook keeps user-set priority at or below a ceiling
# while operators can still raise it.
#
# Hook event: queuejob,modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Highest Priority a normal user may set (range is -1024 to 1023).
MAX_USER_PRIORITY = 0
# Reject instead of clamping.
REJECT = False
# Users who may set any priority.
OPERATORS = ['root']
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    job = e.job
    if job.Priority is None or str(job.Priority) == "":
        e.accept()
    if int(str(job.Priority)) > MAX_USER_PRIORITY:
        if REJECT:
            e.reject("Priority above %d is reserved for operators." % MAX_USER_PRIORITY)
        job.Priority = MAX_USER_PRIORITY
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
