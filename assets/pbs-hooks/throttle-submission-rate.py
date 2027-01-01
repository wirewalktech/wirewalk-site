# throttle-submission-rate.py - Throttle PBS job submissions per user per minute
#
# A shell loop that calls qsub thousands of times can make the server
# unresponsive for everyone. This hook rate-limits submissions per user and
# points the user at job arrays.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import re
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Submissions allowed per user per window.
MAX_PER_WINDOW = 60
# Length of the window.
WINDOW_SECONDS = 60
# Directory for per-user state files (created if missing, on the server host).
STATE_DIR = '/var/spool/pbs/site/submit_rate'
# Users not subject to the limit.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def main(e):
    user = e.requestor
    if user in EXEMPT_USERS or not re.match(r"^[A-Za-z0-9_.-]+$", user):
        e.accept()
    now = time.time()
    if not os.path.isdir(STATE_DIR):
        os.makedirs(STATE_DIR, 0o700)
    path = os.path.join(STATE_DIR, user)
    stamps = []
    try:
        with open(path) as fh:
            stamps = [float(x) for x in fh.read().split()]
    except (IOError, OSError, ValueError):
        pass
    stamps = [t for t in stamps if now - t < WINDOW_SECONDS]
    if len(stamps) >= MAX_PER_WINDOW:
        e.reject("Too many submissions: %d in the last %d seconds. Use a job "
                 "array (qsub -J) for many similar jobs."
                 % (len(stamps), WINDOW_SECONDS))
    stamps.append(now)
    with open(path, "w") as fh:
        fh.write(" ".join("%.1f" % t for t in stamps))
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
