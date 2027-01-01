# sanitize-job-name.py - Enforce a naming pattern for PBS jobs
#
# Job names end up in output file names, accounting records and monitoring
# dashboards. Names with shell metacharacters or hundreds of characters break
# scripts that parse them.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Longest job name accepted.
MAX_LENGTH = 64
# Regular expression a job name must match.
NAME_PATTERN = '^[A-Za-z0-9][A-Za-z0-9_.+=-]*$'
# ------------------------------------------------------------ END CONFIG


def main(e):
    name = str(e.job.Job_Name) if e.job.Job_Name else ""
    if not name:
        e.accept()
    if len(name) > MAX_LENGTH:
        e.reject("Job name is %d characters; the limit is %d."
                 % (len(name), MAX_LENGTH))
    if not re.match(NAME_PATTERN, name):
        e.reject("Job name '%s' has characters that are not allowed. Use "
                 "letters, digits and _ . + = -" % name)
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
