# restrict-qalter-walltime-increase.py - Stop users extending PBS walltime with qalter
#
# If users can qalter walltime upward, every limit checked at submission can
# be undone a minute later. This hook lets walltime go down for anyone and up
# only for listed operators.
#
# Hook event: modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Users allowed to raise walltime.
OPERATORS = ['root']
# Also reject any user walltime change once the job is running.
LOCK_RUNNING_JOBS = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    new = _rl(e.job, "walltime")
    if new is None:
        e.accept()  # this qalter does not touch walltime
    old = _rl(e.job_o, "walltime")
    running = e.job_o.job_state == pbs.JOB_STATE_RUNNING
    if running and LOCK_RUNNING_JOBS:
        e.reject("walltime of a running job can only be changed by an operator.")
    if old is not None and int(new) > int(old):
        e.reject("walltime can be lowered but not raised (%s -> %s). Ask the "
                 "operators if the job needs more time." % (old, new))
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
