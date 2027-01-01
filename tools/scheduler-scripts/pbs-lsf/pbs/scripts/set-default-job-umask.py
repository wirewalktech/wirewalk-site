# set-default-job-umask.py - Set a site umask for PBS job output files
#
# MoM creates a job's stdout and stderr with umask 077 unless the job carries
# a umask attribute, so teammates cannot read each other's output. This hook
# applies a site default and refuses values that allow world write.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# umask applied to job output files when none is given, as octal digits.
DEFAULT_UMASK = '027'
# Reject -W umask values that allow world write.
BLOCK_WORLD_WRITABLE = True
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    if job.umask is None or str(job.umask) == "":
        # PBS keeps the digits as a decimal number and MoM reads them back as
        # octal, so 027 is stored as 27.
        job.umask = int(DEFAULT_UMASK)
        e.accept()
    digits = str(job.umask).zfill(3)
    if BLOCK_WORLD_WRITABLE and not int(digits[-1]) & 2:
        e.reject("umask %s would create world-writable output files." % digits)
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
