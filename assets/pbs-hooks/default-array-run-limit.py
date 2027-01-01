# default-array-run-limit.py - Give large PBS job arrays a default concurrency limit
#
# An array of thousands of subjobs with no concurrency limit starts on every
# free slot the moment it is eligible. This hook applies a default cap that
# users can still lower or, within a ceiling, raise.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Concurrent subjobs when the user gives no %limit.
DEFAULT_RUN_LIMIT = 100
# Highest %limit a user may ask for.
MAX_RUN_LIMIT = 500
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    if not job.array_indices_submitted:
        e.accept()
    current = job.max_run_subjobs
    if current is None or str(current) == "":
        job.max_run_subjobs = DEFAULT_RUN_LIMIT
    elif int(current) > MAX_RUN_LIMIT:
        job.max_run_subjobs = MAX_RUN_LIMIT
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
