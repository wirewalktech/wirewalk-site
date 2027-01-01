# lock-reservation-times.py - Stop users extending PBS reservations
#
# Limits checked when a reservation is created can be undone with pbs_ralter.
# This hook lets users shorten a reservation but not extend it.
#
# Hook event: modifyresv
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Users who may alter reservations freely.
OPERATORS = ['root']
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def _grew(new, old):
    return new is not None and old is not None and int(new) > int(old)


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    new, old = e.resv, e.resv_o
    if _grew(new.reserve_end, old.reserve_end) or \
            _grew(new.reserve_duration, old.reserve_duration):
        e.reject("Reservations can be shortened but not extended. Ask the "
                 "operators if you need more time.")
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
