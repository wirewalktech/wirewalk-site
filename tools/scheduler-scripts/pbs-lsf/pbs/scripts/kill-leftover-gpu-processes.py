# kill-leftover-gpu-processes.py - Kill a PBS job's leftover GPU processes at job end
#
# Processes that detach from the job can survive it and keep GPU memory
# allocated, so the next job on that GPU fails with out-of-memory. This hook
# removes only the processes that belong to the job that just ended.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import signal
import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to nvidia-smi.
NVIDIA_SMI = '/usr/bin/nvidia-smi'
# Location of procfs.
PROC = '/proc'
# Log the processes that would be killed without killing them.
DRY_RUN = False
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


def _job_of(pid):
    try:
        with open(os.path.join(PROC, str(pid), "environ"), "rb") as fh:
            for item in fh.read().split(b"\0"):
                if item.startswith(b"PBS_JOBID="):
                    return item.split(b"=", 1)[1].decode("ascii", "replace")
    except (IOError, OSError):
        pass
    return None


def main(e):
    jid = str(e.job.id)
    rc, out = _run([NVIDIA_SMI, "--query-compute-apps=pid",
                    "--format=csv,noheader"])
    if rc != 0:
        e.accept()  # no GPUs here, or the driver is not loaded
    for tok in out.split():
        if not tok.isdigit() or _job_of(tok) != jid:
            continue
        pbs.logjobmsg(jid, "%s: %s leftover GPU process %s"
                      % (e.hook_name, "would kill" if DRY_RUN else "killing", tok))
        if not DRY_RUN:
            try:
                os.kill(int(tok), signal.SIGKILL)
            except OSError:
                pass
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
