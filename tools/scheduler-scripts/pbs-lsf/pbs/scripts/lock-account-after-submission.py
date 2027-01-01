# lock-account-after-submission.py - Lock the PBS account and project after submission
#
# Checks on the account at submission mean little if qalter -A can swap it
# afterwards. This hook freezes the charging attributes for everyone except
# operators.
#
# Hook event: modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Users allowed to change the account or project.
OPERATORS = ['root']
# Attributes that cannot be changed after submission.
LOCKED = ['Account_Name', 'project']
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    for attr in LOCKED:
        new = getattr(e.job, attr)
        if new is None or str(new) == "":
            continue
        old = getattr(e.job_o, attr)
        if str(new) != str(old if old is not None else ""):
            e.reject("%s cannot be changed after submission (%s -> %s). Delete "
                     "and resubmit the job." % (attr, old, new))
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
