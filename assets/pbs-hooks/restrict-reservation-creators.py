# restrict-reservation-creators.py - Restrict who can create PBS reservations
#
# Reservations take resources out of the scheduler's hands, so most sites want
# them created by staff or by a few trusted project leads. This hook applies a
# user and group allow list with a useful message.
#
# Hook event: resvsub
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import grp
import pwd
import pbs

# ---------------------------------------------------------------- CONFIG
# Users who may create reservations.
ALLOWED_USERS = ['root']
# Unix groups whose members may create reservations.
ALLOWED_GROUPS = ['hpcstaff']
# Users who may create standing reservations.
STANDING_USERS = ['root']
# Who to ask for a reservation.
CONTACT = 'the administrators'
# ------------------------------------------------------------ END CONFIG


def _in_groups(user, groups):
    try:
        primary = grp.getgrgid(pwd.getpwnam(user).pw_gid).gr_name
    except KeyError:
        primary = None
    for name in groups:
        if name == primary:
            return True
        try:
            if user in grp.getgrnam(name).gr_mem:
                return True
        except KeyError:
            pass
    return False


def main(e):
    user = e.requestor
    if user not in ALLOWED_USERS and not _in_groups(user, ALLOWED_GROUPS):
        e.reject("You are not allowed to create reservations. Ask %s." % CONTACT)
    resv = e.resv
    if (resv.reserve_standing or resv.reserve_rrule) and user not in STANDING_USERS:
        e.reject("Standing reservations can only be created by %s." % CONTACT)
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
