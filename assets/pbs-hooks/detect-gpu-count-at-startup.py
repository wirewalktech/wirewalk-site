# detect-gpu-count-at-startup.py - Set a PBS node's GPU count when MoM starts
#
# Hand-maintained ngpus values drift from reality after hardware swaps, and a
# node that advertises a GPU it no longer has fails jobs. This hook sets the
# count from what the driver reports at MoM start.
#
# Hook event: exechost_startup
# Needs site-defined custom resource(s): ngpus, gpu_model
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to nvidia-smi.
NVIDIA_SMI = '/usr/bin/nvidia-smi'
# Also set ngpus=0 on nodes where nvidia-smi is missing or fails.
KEEP_ZERO = False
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


def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    vn = e.vnode_list[me]
    rows = _smi("name")
    if rows is None:
        if KEEP_ZERO:
            vn.resources_available["ngpus"] = 0
        e.accept()
    vn.resources_available["ngpus"] = len(rows)
    if rows:
        vn.resources_available["gpu_model"] = rows[0][0].replace(" ", "_")
    pbs.logmsg(pbs.LOG_DEBUG, "%s: %s has %d GPUs" % (e.hook_name, me, len(rows)))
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
