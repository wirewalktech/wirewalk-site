# restrict-output-paths.py - Reject PBS jobs whose output cannot be delivered
#
# A job submitted from /tmp on a login node, or with -o pointing there, runs
# to completion and then loses its output because that path does not exist on
# the compute node. This hook catches the mistake at submission.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Directories that are not shared between login and compute nodes.
LOCAL_ONLY_PREFIXES = ['/tmp', '/var/tmp', '/dev/shm', '/run']
# Also check the directory qsub was run from.
CHECK_WORKDIR = True
# ------------------------------------------------------------ END CONFIG


def _local(path):
    for prefix in LOCAL_ONLY_PREFIXES:
        if path == prefix or path.startswith(prefix.rstrip("/") + "/"):
            return True
    return False


def main(e):
    job = e.job
    for label, value in (("-o", job.Output_Path), ("-e", job.Error_Path)):
        if not value:
            continue
        path = str(value).split(":", 1)[-1]
        if _local(path):
            e.reject("Output path %s %s is on node-local storage and cannot "
                     "be delivered. Use a shared filesystem." % (label, path))
    env = job.Variable_List
    if CHECK_WORKDIR and env and "PBS_O_WORKDIR" in env:
        workdir = str(env["PBS_O_WORKDIR"])
        if _local(workdir) and not (job.Output_Path and job.Error_Path):
            e.reject("You submitted from %s, which is node-local, so the job's "
                     "output could not be returned. Submit from a shared "
                     "directory or set -o and -e." % workdir)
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
