# cap-reservation-size-and-duration.py - Cap the size and length of PBS reservations
#
# An unrestricted pbs_rsub lets one user fence off the cluster for a week.
# This hook bounds what a user reservation can take: how many cores, for how
# long and how far in the future.
#
# Hook event: resvsub
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Longest user reservation in hours.
MAX_HOURS = 24
# Most cores a user reservation may hold.
MAX_CORES = 512
# Furthest ahead a user reservation may start.
MAX_DAYS_AHEAD = 30
# Users who may create any reservation.
OPERATORS = ['root']
# ------------------------------------------------------------ END CONFIG


def _cores(resv):
    try:
        sel = resv.Resource_List["select"]
    except Exception:
        sel = None
    total = 0
    for part in str(sel or "").split("+"):
        fields = part.split(":")
        if not fields or not fields[0]:
            continue
        count = int(fields.pop(0)) if fields[0].isdigit() else 1
        ncpus = 1
        for f in fields:
            if f.startswith("ncpus="):
                ncpus = int(f.split("=", 1)[1])
        total += count * ncpus
    return total


def main(e):
    if e.requestor in OPERATORS:
        e.accept()
    resv = e.resv
    dur = resv.reserve_duration
    if dur is not None and int(dur) > MAX_HOURS * 3600:
        e.reject("Reservations are limited to %d hours." % MAX_HOURS)
    start = resv.reserve_start
    if start is not None and int(start) > time.time() + MAX_DAYS_AHEAD * 86400:
        e.reject("Reservations can start at most %d days ahead." % MAX_DAYS_AHEAD)
    cores = _cores(resv)
    if cores > MAX_CORES:
        e.reject("Reservation asks for %d cores; the limit is %d."
                 % (cores, MAX_CORES))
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
