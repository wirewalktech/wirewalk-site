# create-job-scratch-dir.py - Create a per-job scratch directory on PBS nodes
#
# Jobs that share one scratch directory overwrite each other's files and leave
# debris nobody owns. A directory per job, owned by the job's user, keeps runs
# apart and makes cleanup a single delete.
#
# Hook event: execjob_begin,execjob_launch
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pwd
import pbs

# ---------------------------------------------------------------- CONFIG
# Node-local directory that holds per-job directories.
SCRATCH_ROOT = '/local/scratch'
# Environment variable that carries the path.
ENV_NAME = 'JOB_SCRATCH'
# Change ownership to the job's user (needs root; set False only for testing).
CHOWN = True
# ------------------------------------------------------------ END CONFIG


def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]


def main(e):
    job = e.job
    path = os.path.join(SCRATCH_ROOT, str(job.id))
    if e.type == pbs.EXECJOB_LAUNCH:
        if os.path.isdir(path):
            e.env[ENV_NAME] = path
        e.accept()
    try:
        if not os.path.isdir(path):
            os.mkdir(path, 0o700)
        if CHOWN:
            pw = pwd.getpwnam(_owner(job))
            os.chown(path, pw.pw_uid, pw.pw_gid)
    except (OSError, KeyError) as exc:
        pbs.logjobmsg(str(job.id), "%s: cannot create %s: %s"
                      % (e.hook_name, path, exc))
        job.rerun()
        e.reject("cannot create job scratch directory on %s"
                 % pbs.get_local_nodename())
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
