# block-suspended-users.py - Block PBS submissions from suspended users
#
# When an account is suspended for policy or security reasons the user should
# get a clear message, not a silent ACL denial. This hook reads a small file
# of suspended users and their reasons.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Lines of 'user YYYY-MM-DD|- reason text'. '-' means no expiry.
SUSPEND_FILE = '/var/spool/pbs/site/suspended_users'
# Who the user should contact, shown in the message.
CONTACT = 'the administrators'
# ------------------------------------------------------------ END CONFIG


def main(e):
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    try:
        fh = open(SUSPEND_FILE)
    except (IOError, OSError):
        e.accept()  # no file means nobody is suspended
    with fh:
        for line in fh:
            parts = line.split(None, 2)
            if len(parts) < 2 or parts[0].startswith("#"):
                continue
            user, until = parts[0], parts[1]
            reason = parts[2].strip() if len(parts) > 2 else "no reason recorded"
            if user != e.requestor:
                continue
            if until != "-" and until < today:
                continue
            e.reject("Your account is suspended from submitting jobs: %s. "
                     "Contact %s." % (reason, CONTACT))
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
