# reject-short-walltime-jobs.py - Reject very short PBS jobs outside the debug queue
#
# Thousands of one-minute jobs cost more in scheduling and node setup than
# they do in compute. This hook pushes that work into job arrays or a task
# farm by refusing tiny walltimes outside queues meant for them.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Smallest walltime accepted outside the exempt queues.
MIN_WALLTIME_SECONDS = 300
# Queues where short jobs are fine.
SHORT_OK_QUEUES = ['debug', 'interactive']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    wt = _rl(job, "walltime")
    if wt is None or _qname(job) in SHORT_OK_QUEUES:
        e.accept()
    if int(wt) < MIN_WALLTIME_SECONDS:
        e.reject("walltime %s is shorter than the %d second minimum. Group short "
                 "tasks into one job or a job array, or use queue %s."
                 % (wt, MIN_WALLTIME_SECONDS, SHORT_OK_QUEUES[0]))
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
