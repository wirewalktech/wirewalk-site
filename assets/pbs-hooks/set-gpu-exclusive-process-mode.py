# set-gpu-exclusive-process-mode.py - Set GPUs to exclusive-process mode for PBS jobs
#
# In the default compute mode several processes can open the same GPU, so a
# stray process silently shares it with the job. Exclusive-process mode makes
# the second process fail instead, which exposes leaks immediately.
#
# Hook event: execjob_begin,execjob_end
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to nvidia-smi.
NVIDIA_SMI = '/usr/bin/nvidia-smi'
# Queues whose GPU nodes run one job at a time.
QUEUES = ['gpu']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _run(cmd, timeout=20):
    """Run a command, return (exit_code, stdout). Never raises."""
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout,
                           universal_newlines=True)
        return p.returncode, p.stdout
    except Exception as exc:
        return 127, str(exc)


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue not in QUEUES or not _rl(job, "ngpus"):
        e.accept()
    mode = "EXCLUSIVE_PROCESS" if e.type == pbs.EXECJOB_BEGIN else "DEFAULT"
    rc, out = _run([NVIDIA_SMI, "-c", mode])
    if rc != 0:
        pbs.logjobmsg(str(job.id), "%s: nvidia-smi -c %s failed: %s"
                      % (e.hook_name, mode, out.strip()[:200]))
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
