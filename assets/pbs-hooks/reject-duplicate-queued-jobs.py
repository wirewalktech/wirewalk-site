# reject-duplicate-queued-jobs.py - Reject accidental duplicate PBS submissions
#
# A script run twice or a retry loop without a check leaves pairs of identical
# jobs that waste allocation and overwrite each other's output. This hook
# spots exact repeats while the first copy is still queued.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Job names that are never treated as duplicates.
IGNORE_NAMES = ['STDIN']
# Users not subject to the check.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _sig(job):
    queue = str(job.queue) if job.queue else ""
    return (str(job.Job_Name or ""), queue, str(_rl(job, "select") or ""),
            str(_rl(job, "ncpus") or ""), int(_rl(job, "walltime") or 0))


def main(e):
    job = e.job
    name = str(job.Job_Name or "")
    if e.requestor in EXEMPT_USERS or not name or name in IGNORE_NAMES:
        e.accept()
    if job.array_indices_submitted:
        e.accept()
    mine = _sig(job)
    for other in pbs.server().jobs():
        if str(other.Job_Owner or "").split("@")[0] != e.requestor:
            continue
        if other.job_state != pbs.JOB_STATE_QUEUED:
            continue
        theirs = _sig(other)
        # a job submitted without -q shows its assigned queue once queued
        if theirs[0] == mine[0] and theirs[2:] == mine[2:] and \
                (not mine[1] or mine[1] == theirs[1]):
            e.reject("An identical job named '%s' is already queued (%s). "
                     "Delete it first or change the job name."
                     % (name, other.id))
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
