# check-infiniband-link.py - Offline PBS nodes whose InfiniBand link is down
#
# A node with a dead fabric port still runs serial jobs but hangs every MPI
# job that includes it. This hook checks the port state and takes the node out
# of the pool for multi-node work.
#
# Hook event: exechost_periodic
# Needs site-defined custom resource(s): ib_ok
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import glob
import pbs

# ---------------------------------------------------------------- CONFIG
# sysfs files holding the port state, for example '4: ACTIVE'.
PORT_GLOB = '/sys/class/infiniband/*/ports/*/state'
# Ports that must be ACTIVE.
MIN_ACTIVE_PORTS = 1
# Offline the node when the requirement is not met.
OFFLINE = True
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'ib: '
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
    paths = glob.glob(PORT_GLOB)
    if not paths:
        e.accept()  # no InfiniBand hardware on this node
    active = 0
    for path in paths:
        try:
            with open(path) as fh:
                if "ACTIVE" in fh.read():
                    active += 1
        except (IOError, OSError):
            pass
    ok = active >= MIN_ACTIVE_PORTS
    e.vnode_list[me].resources_available["ib_ok"] = ok
    if not ok and OFFLINE:
        _offline(e, "%d of %d InfiniBand ports active" % (active, len(paths)))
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
