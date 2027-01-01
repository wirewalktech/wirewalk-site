# audit-qalter-changes.py - Audit every qalter change to PBS jobs
#
# When a job's limits or account change after submission, the accounting log
# tells you that an alter happened but not clearly who asked for what. This
# hook writes old and new values side by side.
#
# Hook event: modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/qalter_audit.jsonl'
# Job attributes to compare.
WATCHED = ['Account_Name',
 'project',
 'Priority',
 'Hold_Types',
 'Execution_Time',
 'Job_Name',
 'Mail_Users',
 'depend']
# Also log changes requested by the server, scheduler and MoM.
LOG_SYSTEM = False
# ------------------------------------------------------------ END CONFIG


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) and not LOG_SYSTEM:
        e.accept()
    new, old = e.job, e.job_o
    changes = {}
    for attr in WATCHED:
        val = getattr(new, attr)
        if val is not None and str(val) != str(getattr(old, attr)):
            changes[attr] = [str(getattr(old, attr)), str(val)]
    for res in new.Resource_List.keys():
        before = old.Resource_List[res]
        after = new.Resource_List[res]
        if str(before) != str(after):
            changes["Resource_List." + res] = [str(before), str(after)]
    if changes:
        _append(LOG_FILE, {"ts": int(time.time()), "job": str(old.id),
                           "by": e.requestor, "from_host": e.requestor_host,
                           "owner": str(old.Job_Owner or ""), "changes": changes})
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
