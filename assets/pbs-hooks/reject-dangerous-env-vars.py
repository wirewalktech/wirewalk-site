# reject-dangerous-env-vars.py - Reject PBS jobs that export LD_PRELOAD and similar
#
# qsub -V from a remote desktop or wrapper session copies variables like
# LD_PRELOAD that point at libraries missing on the compute nodes, and every
# command in the job then prints errors or crashes. This hook names the
# variable so the user can unset it.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Variables that must not be exported into jobs.
BLOCKED_VARS = ['LD_PRELOAD', 'LD_AUDIT', 'BASH_ENV', 'ENV', 'PROMPT_COMMAND']
# Users allowed to export them.
EXEMPT_USERS = []
# ------------------------------------------------------------ END CONFIG


def main(e):
    env = e.job.Variable_List
    if not env or e.requestor in EXEMPT_USERS:
        e.accept()
    bad = [v for v in BLOCKED_VARS if v in env and str(env[v]) != ""]
    if bad:
        e.reject("The job exports %s, which breaks programs on the compute "
                 "nodes. Unset it before qsub, or do not use qsub -V."
                 % ", ".join(bad))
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
