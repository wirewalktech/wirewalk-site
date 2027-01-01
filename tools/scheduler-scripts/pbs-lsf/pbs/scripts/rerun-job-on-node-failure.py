# rerun-job-on-node-failure.py - Requeue PBS jobs that exit with infrastructure error codes
#
# When a job dies because the node lost a mount or a GPU, the user should not
# have to notice and resubmit. If your wrappers exit with agreed codes for
# such faults, this hook puts the job back in the queue.
#
# Hook event: execjob_epilogue
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Exit codes that mean 'infrastructure problem, try again' at your site.
RERUN_EXIT_CODES = [75, 99]
# Give up after the job has run this many times.
MAX_RUNS = 3
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    if not job.in_ms_mom() or job.Exit_status is None:
        e.accept()
    status = int(job.Exit_status)
    if status not in RERUN_EXIT_CODES:
        e.accept()
    rerunable = job.Rerunable
    if rerunable is not None and str(rerunable) in ("0", "False", "false", "n"):
        e.accept()
    runs = int(job.run_count or 1)
    if runs >= MAX_RUNS:
        pbs.logjobmsg(str(job.id), "%s: exit %d after %d runs, not requeueing"
                      % (e.hook_name, status, runs))
        e.accept()
    pbs.logjobmsg(str(job.id), "%s: exit %d, requeueing (run %d of %d)"
                  % (e.hook_name, status, runs, MAX_RUNS))
    job.rerun()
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
