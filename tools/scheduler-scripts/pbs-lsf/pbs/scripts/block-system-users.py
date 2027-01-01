# block-system-users.py - Block root and system accounts from running PBS jobs
#
# Jobs run as root or as a service account bypass quotas and leave files other
# users cannot clean up. This hook refuses them at submission unless the
# account is explicitly allowed.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pwd
import pbs

# ---------------------------------------------------------------- CONFIG
# Lowest UID allowed to submit jobs.
MIN_UID = 1000
# Accounts that may never submit.
DENY_USERS = ['root', 'nobody']
# Service accounts allowed even though their UID is low.
ALLOW_USERS = []
# ------------------------------------------------------------ END CONFIG


def main(e):
    user = e.requestor
    if user in ALLOW_USERS:
        e.accept()
    if user in DENY_USERS:
        e.reject("User '%s' is not allowed to submit jobs." % user)
    try:
        uid = pwd.getpwnam(user).pw_uid
    except KeyError:
        # Unknown on the server host (for example a remote realm): let PBS decide.
        e.accept()
    if uid < MIN_UID:
        e.reject("Account '%s' (uid %d) is a system account and cannot submit "
                 "jobs." % (user, uid))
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
