# require-account-string.py - Require an account string on every PBS job
#
# Usage that is not tagged with an account cannot be billed or reported. This
# hook makes the account string mandatory and checks that it looks like one of
# yours.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Regular expression a valid account string must match.
ACCOUNT_PATTERN = '^[a-z]+[0-9]{3,6}$'
# Queues that do not need an account.
EXEMPT_QUEUES = ['debug']
# Users that do not need an account.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    if e.requestor in EXEMPT_USERS or _qname(job) in EXEMPT_QUEUES:
        e.accept()
    acct = str(job.Account_Name) if job.Account_Name else ""
    if not acct:
        e.reject("No account given. Submit with: qsub -A <account> ...")
    if not re.match(ACCOUNT_PATTERN, acct):
        e.reject("Account '%s' is not a valid account string." % acct)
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
