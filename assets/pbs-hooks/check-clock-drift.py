# check-clock-drift.py - Offline PBS nodes whose clock has drifted
#
# Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes
# build tools rebuild everything. This hook checks the offset reported by
# chrony and removes badly drifted nodes.
#
# Hook event: exechost_periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to chronyc.
CHRONYC = '/usr/bin/chronyc'
# Largest tolerated offset from NTP time.
MAX_OFFSET_SECONDS = 1.0
# Treat an unreachable chronyd as a failure.
REQUIRE_CHRONY = False
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'clock: '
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
    rc, out = _run([CHRONYC, "tracking"], 15)
    m = re.search(r"System time\s*:\s*([0-9.]+) seconds", out) if rc == 0 else None
    if m is None:
        if REQUIRE_CHRONY:
            _offline(e, "chronyd does not answer")
        e.accept()
    offset = float(m.group(1))
    if offset > MAX_OFFSET_SECONDS:
        _offline(e, "clock is %.3f s off" % offset)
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
