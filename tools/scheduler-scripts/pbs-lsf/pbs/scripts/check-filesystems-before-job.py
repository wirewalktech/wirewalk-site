# check-filesystems-before-job.py - Check required filesystems before a PBS job starts
#
# A node that lost its parallel filesystem mount accepts jobs and fails each
# one within seconds, draining the queue. This hook tests the mounts before
# every job and removes the node from service at the first failure.
#
# Hook event: execjob_begin
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Paths that must be mount points.
REQUIRED_MOUNTS = ['/home', '/scratch']
# Directories where a write test is performed (as root).
WRITE_TEST_DIRS = []
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'fs-check: '
# ------------------------------------------------------------ END CONFIG


def _offline(e, reason):
    """Mark this host's vnode offline with a comment the admins can grep."""
    me = pbs.get_local_nodename()
    if me in e.vnode_list:
        vn = e.vnode_list[me]
        vn.state = pbs.ND_OFFLINE
        vn.comment = "%s%s" % (COMMENT_PREFIX, reason)
    pbs.logmsg(pbs.LOG_WARNING, "%s: offlining %s: %s" % (e.hook_name, me, reason))


def _problem():
    for path in REQUIRED_MOUNTS:
        if not os.path.ismount(path):
            return "%s is not mounted" % path
    for path in WRITE_TEST_DIRS:
        probe = os.path.join(path, ".pbs_fscheck.%d" % os.getpid())
        try:
            with open(probe, "w") as fh:
                fh.write("x")
            os.unlink(probe)
        except (IOError, OSError) as exc:
            return "%s is not writable (%s)" % (path, exc.strerror)
    return None


def main(e):
    reason = _problem()
    if reason is None:
        e.accept()
    _offline(e, reason)
    e.job.rerun()
    e.reject("%s on %s; job requeued" % (reason, pbs.get_local_nodename()))


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
