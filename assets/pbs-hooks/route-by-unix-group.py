# route-by-unix-group.py - Route PBS jobs to a queue by Unix group
#
# Groups that bought nodes expect their jobs to land on them without
# remembering a queue name. This hook maps group membership to a queue at
# submission.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import grp
import pwd
import pbs

# ---------------------------------------------------------------- CONFIG
# Ordered list of [unix group, queue]. First match wins.
GROUP_QUEUES = [['chem', 'chem-q'], ['physics', 'phys-q']]
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def _groups(user):
    try:
        pw = pwd.getpwnam(user)
    except KeyError:
        return set()
    names = set([grp.getgrgid(pw.pw_gid).gr_name])
    names.update(g.gr_name for g in grp.getgrall() if user in g.gr_mem)
    return names


def main(e):
    job = e.job
    if _qname(job):
        e.accept()
    mine = _groups(e.requestor)
    for group, queue in GROUP_QUEUES:
        if group in mine:
            dest = pbs.server().queue(queue)
            if dest is not None:
                job.queue = dest
            break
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
