# publish-node-power-draw.py - Publish each PBS node's power draw as a resource
#
# To manage a power budget you first need to see power next to the scheduler's
# view of each node. This hook turns the RAPL energy counters into watts and
# publishes the figure where pbsnodes and other hooks can read it.
#
# Hook event: exechost_periodic
# Needs site-defined custom resource(s): node_power_w
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import glob
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Package energy counters (microjoules).
RAPL_GLOB = '/sys/class/powercap/intel-rapl:[0-9]*/energy_uj'
# Previous reading.
STATE_FILE = '/var/spool/pbs/mom_priv/power_sample'
# Readings above this (for example after a counter wrap) are discarded.
MAX_PLAUSIBLE_W = 5000
# ------------------------------------------------------------ END CONFIG


def _rapl_joules():
    """Sum of the package energy counters in joules, or None without RAPL."""
    total, found = 0.0, False
    for path in glob.glob(RAPL_GLOB):
        try:
            with open(path) as fh:
                total += int(fh.read().strip()) / 1e6
            found = True
        except (IOError, OSError, ValueError):
            pass
    return total if found else None


def main(e):
    me = pbs.get_local_nodename()
    joules = _rapl_joules()
    if joules is None or me not in e.vnode_list:
        e.accept()
    now = time.time()
    prev = None
    try:
        with open(STATE_FILE) as fh:
            prev = [float(x) for x in fh.read().split()]
    except (IOError, OSError, ValueError):
        pass
    with open(STATE_FILE, "w") as fh:
        fh.write("%r %r\n" % (now, joules))
    if prev and len(prev) == 2 and now > prev[0]:
        watts = (joules - prev[1]) / (now - prev[0])
        if 0 <= watts <= MAX_PLAUSIBLE_W:
            e.vnode_list[me].resources_available["node_power_w"] = int(round(watts))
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
