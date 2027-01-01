# guard-cluster-power-cap.py - Delay large PBS jobs while the cluster is near its power cap
#
# Sites with a contracted power limit or limited cooling need the scheduler to
# stop adding load when draw is high. This hook uses the per-node power
# figures to hold back big job starts until draw falls.
#
# Hook event: runjob
# Needs site-defined custom resource(s): node_power_w
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Total CPU package power at which large starts are held back.
POWER_CAP_KW = 400.0
# Jobs with more cores than this are delayed while over the cap.
BIG_JOB_CORES = 256
# Queues never delayed.
EXEMPT_QUEUES = ['priority']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue in EXEMPT_QUEUES or int(_rl(job, "ncpus") or 0) <= BIG_JOB_CORES:
        e.accept()
    total_w = 0
    for vn in pbs.server().vnodes():
        try:
            total_w += int(vn.resources_available["node_power_w"] or 0)
        except Exception:
            pass
    if total_w / 1000.0 > POWER_CAP_KW:
        e.reject("cluster draw %.0f kW is over the %.0f kW cap; large job starts "
                 "are delayed" % (total_w / 1000.0, POWER_CAP_KW))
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
