# strip-subjob-mail-for-arrays.py - Stop per-subjob mail from large PBS job arrays
#
# With -m bej every subjob of an array sends its own begin and end mail. On a
# large array that floods the mail relay and gets the cluster's sender address
# blocklisted.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Largest array that may send mail for each subjob.
MAX_SUBJOBS_WITH_MAIL = 20
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    points = str(job.Mail_Points) if job.Mail_Points else ""
    spec = str(job.array_indices_submitted) if job.array_indices_submitted else ""
    if not spec or "j" not in points:
        e.accept()
    m = re.match(r"^(\d+)-(\d+)(?::(\d+))?", spec)
    count = 1
    if m:
        count = (int(m.group(2)) - int(m.group(1))) // int(m.group(3) or 1) + 1
    if count > MAX_SUBJOBS_WITH_MAIL:
        job.Mail_Points = points.replace("j", "") or "n"
        pbs.logmsg(pbs.LOG_DEBUG, "%s: removed per-subjob mail from %d-element "
                   "array of %s" % (e.hook_name, count, e.requestor))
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
