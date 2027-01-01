# check-memory-errors.py - Offline PBS nodes with uncorrectable memory errors
#
# A failing DIMM first shows as a rising count of corrected errors and then as
# uncorrected ones that crash jobs or corrupt results. This hook watches the
# EDAC counters and removes the node before users notice.
#
# Hook event: exechost_periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import glob
import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Glob of memory controller directories.
EDAC_GLOB = '/sys/devices/system/edac/mc/mc*'
# Correctable errors since boot that trigger an offline.
MAX_CORRECTABLE = 1000
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'memory: '
# ------------------------------------------------------------ END CONFIG


def _offline(e, reason):
    """Mark this host's vnode offline with a comment the admins can grep."""
    me = pbs.get_local_nodename()
    if me in e.vnode_list:
        vn = e.vnode_list[me]
        vn.state = pbs.ND_OFFLINE
        vn.comment = "%s%s" % (COMMENT_PREFIX, reason)
    pbs.logmsg(pbs.LOG_WARNING, "%s: offlining %s: %s" % (e.hook_name, me, reason))


def _count(name):
    total = 0
    for mc in glob.glob(EDAC_GLOB):
        try:
            with open(os.path.join(mc, name)) as fh:
                total += int(fh.read().strip() or 0)
        except (IOError, OSError, ValueError):
            pass
    return total


def main(e):
    ue, ce = _count("ue_count"), _count("ce_count")
    if ue > 0:
        _offline(e, "%d uncorrectable memory errors" % ue)
    elif ce > MAX_CORRECTABLE:
        _offline(e, "%d correctable memory errors since boot" % ce)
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
