# report-stuck-queued-jobs.py - Report PBS jobs that have been queued for too long
#
# Jobs that can never run, because of an impossible request or a limit nobody
# will lift, sit in the queue for months. A regular listing with the
# scheduler's own comment makes them easy to find and fix or delete.
#
# Hook event: periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Age at which a queued job is reported.
MAX_QUEUED_DAYS = 14
# Report rewritten on every run.
REPORT_FILE = '/var/spool/pbs/site/stuck_jobs.tsv'
# ------------------------------------------------------------ END CONFIG


def main(e):
    now = time.time()
    rows = []
    for job in pbs.server().jobs():
        if job.job_state != pbs.JOB_STATE_QUEUED or not job.qtime:
            continue
        age_days = (now - int(job.qtime)) / 86400.0
        if age_days >= MAX_QUEUED_DAYS:
            rows.append((age_days, str(job.id),
                         str(job.Job_Owner or "").split("@")[0],
                         str(job.queue) if job.queue else "",
                         str(job.comment or "")))
    rows.sort(reverse=True)
    try:
        with open(REPORT_FILE, "w") as fh:
            fh.write("days\tjob\towner\tqueue\tcomment\n")
            for r in rows:
                fh.write("%.1f\t%s\t%s\t%s\t%s\n" % r)
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "%s: cannot write report: %s" % (e.hook_name, exc))
    for r in rows:
        pbs.logmsg(pbs.LOG_DEBUG, "%s: job %s of %s queued %.1f days: %s"
                   % (e.hook_name, r[1], r[2], r[0], r[4]))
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
