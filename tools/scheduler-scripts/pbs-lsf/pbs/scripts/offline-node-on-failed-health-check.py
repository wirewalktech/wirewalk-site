# offline-node-on-failed-health-check.py - Run a health script from PBS MoM and offline bad nodes
#
# Most sites already have a node health script; what is missing is the link to
# the scheduler. This hook runs the script from MoM, takes the node out of
# service on failure and returns it once the script passes, without touching
# nodes an admin offlined by hand.
#
# Hook event: exechost_periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Executable that exits 0 when the node is healthy and prints a reason
# otherwise.
HEALTH_SCRIPT = '/opt/site/bin/node_health'
# Seconds before the script is considered hung (which counts as a failure).
TIMEOUT = 60
# File that remembers this hook offlined the node.
MARKER = '/var/spool/pbs/mom_priv/health_offline'
# Prefix of the vnode comment.
COMMENT_PREFIX = 'health: '
# Bring the node back when the script passes again.
AUTO_ONLINE = True
# ------------------------------------------------------------ END CONFIG


def _run(cmd, timeout=20):
    """Run a command, return (exit_code, stdout). Never raises."""
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout,
                           universal_newlines=True)
        return p.returncode, p.stdout
    except Exception as exc:
        return 127, str(exc)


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
    if me not in e.vnode_list or not os.access(HEALTH_SCRIPT, os.X_OK):
        e.accept()
    rc, out = _run([HEALTH_SCRIPT], TIMEOUT)
    if rc != 0:
        first = (out.strip().splitlines() or ["exit code %d" % rc])[0][:200]
        _offline(e, first)
        with open(MARKER, "w") as fh:
            fh.write(first + "\n")
    elif AUTO_ONLINE and os.path.exists(MARKER):
        vn = e.vnode_list[me]
        vn.state = pbs.ND_FREE
        vn.comment = None
        os.unlink(MARKER)
        pbs.logmsg(pbs.LOG_DEBUG, "%s: %s healthy again, back online"
                   % (e.hook_name, me))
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
