# restrict-qmove-destinations.py - Control which PBS queues users can qmove jobs into
#
# qmove lets a user sidestep the checks made at submission by moving a queued
# job into a queue with looser limits. This hook applies a simple allow table
# to moves.
#
# Hook event: movejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Queues users may not move jobs into.
PROTECTED_DESTINATIONS = ['priority', 'himem', 'gpu']
# Jobs in queues starting with these prefixes followed by a digit (reservation
# queues) cannot be moved out.
LOCKED_SOURCE_PREFIXES = ['R', 'S']
# Users exempt from the checks.
OPERATORS = ['root']
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    dest = str(e.job.queue) if e.job.queue else ""
    src = str(e.src_queue) if e.src_queue else ""
    if dest in PROTECTED_DESTINATIONS:
        e.reject("Jobs cannot be moved into queue '%s'. Delete and resubmit "
                 "with -q %s." % (dest, dest))
    for prefix in LOCKED_SOURCE_PREFIXES:
        if re.match(r"^%s\d+$" % re.escape(prefix), src):
            e.reject("Jobs cannot be moved out of reservation queue '%s'." % src)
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
