# restrict-submit-hosts.py - Allow PBS job submission only from login nodes
#
# Jobs that submit jobs from compute nodes can multiply without limit and
# bypass login-node controls. This hook accepts submissions only from hosts
# you name.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Regular expressions matched against the submitting host name.
ALLOWED_HOST_PATTERNS = ['^login\\d+', '^pbs-server']
# Users allowed to submit from anywhere.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def main(e):
    host = e.requestor_host or ""
    if e.requestor in EXEMPT_USERS:
        e.accept()
    for pat in ALLOWED_HOST_PATTERNS:
        if re.search(pat, host):
            e.accept()
    e.reject("Job submission from host '%s' is not allowed. Submit from a "
             "login node." % host)


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
