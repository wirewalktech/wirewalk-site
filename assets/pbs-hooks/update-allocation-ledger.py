# update-allocation-ledger.py - Deduct used core-hours from a ledger when PBS jobs end
#
# Balance checks are only as good as the balance they read. This hook keeps a
# simple ledger current by charging each job for the cores it held and the
# time it actually ran.
#
# Hook event: jobobit
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import os
import pbs

# ---------------------------------------------------------------- CONFIG
# JSON object mapping account to remaining core-hours.
LEDGER_FILE = '/var/spool/pbs/site/allocations.json'
# Charge jobs that ended with a non-zero exit status.
CHARGE_FAILED_JOBS = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _ru(job, name):
    try:
        return job.resources_used[name]
    except Exception:
        return None


def main(e):
    job = e.job
    acct = str(job.Account_Name) if job.Account_Name else ""
    used = _ru(job, "walltime")
    if not acct or used is None:
        e.accept()
    if not CHARGE_FAILED_JOBS and job.Exit_status not in (None, 0):
        e.accept()
    try:
        with open(LEDGER_FILE) as fh:
            ledger = json.load(fh)
    except (IOError, OSError, ValueError):
        pbs.logmsg(pbs.LOG_WARNING, "%s: cannot read %s" % (e.hook_name, LEDGER_FILE))
        e.accept()
    if acct not in ledger:
        e.accept()
    ncpus = _rl(job, "ncpus") or _ru(job, "ncpus") or 1
    charge = int(ncpus) * int(used) / 3600.0
    ledger[acct] = round(float(ledger[acct]) - charge, 3)
    tmp = LEDGER_FILE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(ledger, fh, indent=1, sort_keys=True)
    os.rename(tmp, LEDGER_FILE)
    pbs.logmsg(pbs.LOG_DEBUG, "%s: charged %.2f core-hours to %s for %s"
               % (e.hook_name, charge, acct, job.id))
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
