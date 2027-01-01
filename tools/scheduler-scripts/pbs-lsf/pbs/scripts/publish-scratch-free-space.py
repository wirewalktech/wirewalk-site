# publish-scratch-free-space.py - Publish free local scratch space as a PBS resource
#
# Jobs that need local scratch fail when they land on a node whose disk is
# full of someone else's leftovers. Publishing the free space lets jobs ask
# for it and lets you see which nodes need cleaning.
#
# Hook event: exechost_periodic
# Needs site-defined custom resource(s): local_scratch_free
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Filesystem to measure.
SCRATCH_PATH = '/local/scratch'
# Below this much free space the node is considered unusable.
MIN_FREE_GB = 5
# Take the node offline when it is below the minimum.
OFFLINE_WHEN_LOW = False
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'scratch: '
# ------------------------------------------------------------ END CONFIG


def _offline(e, reason):
    """Mark this host's vnode offline with a comment the admins can grep."""
    me = pbs.get_local_nodename()
    if me in e.vnode_list:
        vn = e.vnode_list[me]
        vn.state = pbs.ND_OFFLINE
        vn.comment = "%s%s" % (COMMENT_PREFIX, reason)
    pbs.logmsg(pbs.LOG_WARNING, "%s: offlining %s: %s" % (e.hook_name, me, reason))


def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    try:
        st = os.statvfs(SCRATCH_PATH)
    except OSError:
        e.accept()
    free_mb = st.f_bavail * st.f_frsize // (1024 * 1024)
    e.vnode_list[me].resources_available["local_scratch_free"] = \
        pbs.size("%dmb" % free_mb)
    if OFFLINE_WHEN_LOW and free_mb < MIN_FREE_GB * 1024:
        _offline(e, "only %d MB free on %s" % (free_mb, SCRATCH_PATH))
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
