# remove-job-scratch-dir.py - Remove the per-job scratch directory when a PBS job ends
#
# Local scratch fills up within days if job directories are not removed, and
# the next job then fails with no space. This hook removes each job's
# directory as the job leaves the node.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import shutil
import pbs

# ---------------------------------------------------------------- CONFIG
# Node-local directory that holds per-job directories.
SCRATCH_ROOT = '/local/scratch'
# Keep the directory when the job exited non-zero, for debugging.
KEEP_ON_FAILURE = False
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    jid = str(job.id)
    path = os.path.join(SCRATCH_ROOT, jid)
    safe = (jid and "/" not in jid and jid not in (".", "..") and
            os.path.isdir(path) and not os.path.islink(path) and
            os.path.dirname(os.path.realpath(path)) == os.path.realpath(SCRATCH_ROOT))
    if not safe:
        e.accept()
    if KEEP_ON_FAILURE and job.Exit_status not in (None, 0):
        pbs.logjobmsg(jid, "%s: keeping %s (exit status %s)"
                      % (e.hook_name, path, job.Exit_status))
        e.accept()
    try:
        shutil.rmtree(path)
    except OSError as exc:
        pbs.logjobmsg(jid, "%s: could not remove %s: %s" % (e.hook_name, path, exc))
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
