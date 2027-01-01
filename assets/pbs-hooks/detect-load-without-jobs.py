# detect-load-without-jobs.py - Flag PBS nodes that are busy but run no jobs
#
# A node with a load of 40 and no jobs is running something that escaped the
# batch system: leftover processes, a user logged in over ssh, or a runaway
# daemon. The next job placed there will run slowly for no visible reason.
#
# Hook event: exechost_periodic
# Needs site-defined custom resource(s): load_ok
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Load average a node with no jobs should stay under.
IDLE_LOAD_LIMIT = 2.0
# File to read the load average from.
LOADAVG = '/proc/loadavg'
# ------------------------------------------------------------ END CONFIG


def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    try:
        with open(LOADAVG) as fh:
            load5 = float(fh.read().split()[1])
    except (IOError, OSError, ValueError, IndexError):
        e.accept()
    busy_without_jobs = len(e.job_list.keys()) == 0 and load5 > IDLE_LOAD_LIMIT
    e.vnode_list[me].resources_available["load_ok"] = not busy_without_jobs
    if busy_without_jobs:
        pbs.logmsg(pbs.LOG_WARNING, "%s: %s has load %.1f but no jobs"
                   % (e.hook_name, me, load5))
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
