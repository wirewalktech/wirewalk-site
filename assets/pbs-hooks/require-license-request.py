# require-license-request.py - Add missing license requests to PBS jobs
#
# A job that starts without a license seat sits idle on its nodes or fails
# after queueing for hours. If jobs request the license as a resource, the
# scheduler only starts them when a seat is free.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): lic_solver
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Map of software name to [license resource, seats per job].
LICENSE_MAP = {'solver': ['lic_solver', 1]}
# Add the license request automatically instead of rejecting.
AUTO_ADD = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def main(e):
    job = e.job
    software = _rl(job, "software")
    if not software or str(software) not in LICENSE_MAP:
        e.accept()
    resource, seats = LICENSE_MAP[str(software)]
    if _rl(job, resource):
        e.accept()
    if not AUTO_ADD:
        e.reject("Jobs using %s must request a license: add -l %s=%d"
                 % (software, resource, seats))
    job.Resource_List[resource] = seats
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
