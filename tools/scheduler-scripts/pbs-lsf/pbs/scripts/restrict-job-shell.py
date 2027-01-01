# restrict-job-shell.py - Restrict the shells PBS jobs may request
#
# A -S path that exists on the user's laptop or on the login node but not on
# the compute nodes makes the job die at start with no output. This hook
# checks the requested shell against what the compute image provides.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Interpreters present on the compute nodes.
ALLOWED_SHELLS = ['/bin/bash',
 '/bin/sh',
 '/bin/tcsh',
 '/bin/zsh',
 '/usr/bin/bash',
 '/usr/bin/python3']
# ------------------------------------------------------------ END CONFIG


def main(e):
    shells = e.job.Shell_Path_List
    if not shells:
        e.accept()
    for entry in str(shells).split(","):
        path = entry.split("@", 1)[0].strip()
        if path and path not in ALLOWED_SHELLS:
            e.reject("Shell '%s' (qsub -S) is not available on the compute "
                     "nodes. Allowed: %s" % (path, ", ".join(ALLOWED_SHELLS)))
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
