# publish-gpu-health.py - Publish GPU health as a PBS node resource
#
# GPU faults usually show up as rising ECC counts or temperatures before jobs
# start failing. This hook turns those readings into a node resource that
# admins can list and jobs can select on, and offlines nodes with hard errors.
#
# Hook event: exechost_periodic
# Needs site-defined custom resource(s): gpu_health, gpu_temp
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to nvidia-smi.
NVIDIA_SMI = '/usr/bin/nvidia-smi'
# Temperature above which a GPU is reported hot.
MAX_TEMP_C = 90
# Take the node offline when uncorrected ECC errors are present.
OFFLINE_ON_ECC = True
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'gpu-health: '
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


def _smi(fields):
    """Query nvidia-smi; return a list of rows (lists of strings) or None."""
    rc, out = _run([NVIDIA_SMI, "--query-gpu=" + fields,
                    "--format=csv,noheader,nounits"])
    if rc != 0:
        return None
    return [[c.strip() for c in line.split(",")] for line in out.splitlines()
            if line.strip()]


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
    rows = _smi("temperature.gpu,ecc.errors.uncorrected.volatile.total")
    if rows is None:
        e.accept()  # not a GPU node
    temps, ecc = [], 0
    for row in rows:
        if row[0].isdigit():
            temps.append(int(row[0]))
        if len(row) > 1 and row[1].isdigit():
            ecc += int(row[1])
    vn = e.vnode_list[me]
    hottest = max(temps) if temps else 0
    health = "ecc" if ecc else ("hot" if hottest > MAX_TEMP_C else "ok")
    vn.resources_available["gpu_health"] = health
    vn.resources_available["gpu_temp"] = hottest
    if ecc and OFFLINE_ON_ECC:
        _offline(e, "%d uncorrected ECC errors" % ecc)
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
