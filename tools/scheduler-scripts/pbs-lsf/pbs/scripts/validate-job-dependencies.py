# validate-job-dependencies.py - Validate PBS job dependencies at submission
#
# A dependency on a job ID that never existed, or that belongs to someone
# else, leaves the new job held with no obvious reason. This hook checks the
# IDs while the user is still looking at the terminal.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Reject dependencies on jobs owned by another user.
REQUIRE_SAME_OWNER = True
# Largest number of job IDs in one depend list.
MAX_DEPENDENCIES = 50
# ------------------------------------------------------------ END CONFIG


def main(e):
    dep = e.job.depend
    if not dep:
        e.accept()
    ids = []
    for clause in str(dep).split(","):
        parts = clause.split(":")
        if parts[0] == "on":
            continue  # "on:count" carries a number, not job IDs
        ids.extend(p for p in parts[1:] if p)
    if len(ids) > MAX_DEPENDENCIES:
        e.reject("Too many dependencies (%d, limit %d)." % (len(ids), MAX_DEPENDENCIES))
    for jid in ids:
        jid = jid.split("@")[0]
        other = pbs.server().job(jid)
        if other is None:
            e.reject("Dependency on job %s, which does not exist (finished jobs "
                     "cannot be depended on)." % jid)
        owner = str(other.Job_Owner or "").split("@")[0]
        if REQUIRE_SAME_OWNER and owner != e.requestor:
            e.reject("Dependency on job %s, which belongs to %s." % (jid, owner))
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
