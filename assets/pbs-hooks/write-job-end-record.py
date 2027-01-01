# write-job-end-record.py - Write a JSON record when each PBS job ends
#
# The accounting E record holds everything about a finished job but in a
# key=value format with its own quoting rules. This hook writes the same facts
# as JSON at the moment the job ends, so dashboards need no custom parser.
#
# Hook event: jobobit
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/job_end.jsonl'
# ------------------------------------------------------------ END CONFIG


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def _res(holder):
    out = {}
    for k in holder.keys():
        out[k] = str(holder[k])
    return out


def main(e):
    job = e.job
    _append(LOG_FILE, {
        "ts": int(time.time()), "job": str(job.id),
        "owner": str(job.Job_Owner or "").split("@")[0],
        "queue": str(job.queue) if job.queue else "",
        "name": str(job.Job_Name or ""), "project": str(job.project or ""),
        "account": str(job.Account_Name or ""),
        "exit_status": job.Exit_status, "run_count": job.run_count,
        "exec_host": str(job.exec_host or ""),
        "requested": _res(job.Resource_List), "used": _res(job.resources_used)})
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
