# log-submissions-as-json.py - Log every PBS job submission as a JSON line
#
# The accounting log records jobs once they are queued, in a format that needs
# a parser, and says nothing about rejected submissions that came before. A
# JSON line per accepted submission is easy to ship to a log platform and to
# search.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/submissions.jsonl'
# Also record the names (not values) of exported environment variables.
INCLUDE_ENV_NAMES = False
# ------------------------------------------------------------ END CONFIG


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def main(e):
    job = e.job
    record = {
        "ts": int(time.time()),
        "user": e.requestor,
        "host": e.requestor_host,
        "queue": str(job.queue) if job.queue else "",
        "name": str(job.Job_Name or ""),
        "project": str(job.project or ""),
        "account": str(job.Account_Name or ""),
        "interactive": bool(job.interactive),
        "array": str(job.array_indices_submitted or ""),
        "resources": dict((k, str(job.Resource_List[k]))
                          for k in job.Resource_List.keys()),
    }
    if INCLUDE_ENV_NAMES and job.Variable_List:
        record["env_names"] = sorted(job.Variable_List.keys())
    _append(LOG_FILE, record)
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
