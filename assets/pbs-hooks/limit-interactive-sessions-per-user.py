# limit-interactive-sessions-per-user.py - Limit concurrent interactive PBS sessions per user
#
# Queue run limits only work when interactive jobs live in one queue. This
# hook counts interactive jobs wherever they are, so a user cannot open a
# dozen sessions across queues.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Interactive jobs (queued or running) allowed per user.
MAX_SESSIONS = 2
# Users not subject to the limit.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    if not job.interactive or e.requestor in EXEMPT_USERS:
        e.accept()
    count = 0
    for other in pbs.server().jobs():
        if other.interactive and \
                str(other.Job_Owner or "").split("@")[0] == e.requestor:
            count += 1
    if count >= MAX_SESSIONS:
        e.reject("You already have %d interactive job(s); the limit is %d. "
                 "Close one first (qdel)." % (count, MAX_SESSIONS))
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
