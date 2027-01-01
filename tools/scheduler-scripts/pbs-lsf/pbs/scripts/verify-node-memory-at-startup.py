# verify-node-memory-at-startup.py - Offline PBS nodes that boot with missing memory
#
# A node that trains out a bad DIMM at boot comes up looking healthy with less
# memory than its peers, and jobs sized for the node type then fail or swap.
# This hook catches the shortfall at MoM start.
#
# Hook event: exechost_startup
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Ordered list of [host name regex, expected memory in GB].
EXPECTED_GB = [['^gpu', 512], ['^himem', 1024], ['.*', 256]]
# Shortfall allowed for firmware and kernel reservations.
TOLERANCE_PERCENT = 5
# File to read MemTotal from.
MEMINFO = '/proc/meminfo'
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'memsize: '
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
    total_gb = None
    try:
        with open(MEMINFO) as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    total_gb = int(line.split()[1]) / 1048576.0
    except (IOError, OSError, ValueError, IndexError):
        pass
    if total_gb is None:
        e.accept()
    for pattern, expected in EXPECTED_GB:
        if re.search(pattern, me):
            if total_gb < expected * (100 - TOLERANCE_PERCENT) / 100.0:
                _offline(e, "%.0f GB present, %d GB expected" % (total_gb, expected))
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
