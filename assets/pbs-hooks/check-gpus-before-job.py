# check-gpus-before-job.py - Check GPU health on the node before a PBS job starts
#
# A GPU that has fallen off the bus makes every job sent to that node fail in
# its first seconds, and the scheduler keeps sending more. This hook tests the
# GPUs first, takes the node out and puts the job back in the queue.
#
# Hook event: execjob_begin
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to nvidia-smi.
NVIDIA_SMI = '/usr/bin/nvidia-smi'
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'gpu-check: '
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
    job = e.job
    if not _rl(job, "ngpus"):
        e.accept()
    me = pbs.get_local_nodename()
    expected = 0
    if me in e.vnode_list:
        try:
            expected = int(e.vnode_list[me].resources_available["ngpus"] or 0)
        except Exception:
            expected = 0
    rows = _smi("index")
    if rows is None:
        reason = "nvidia-smi failed"
    elif len(rows) < max(expected, 1):
        reason = "%d of %d GPUs answer" % (len(rows), expected)
    else:
        e.accept()
    _offline(e, reason)
    job.rerun()
    e.reject("%s on %s; job requeued" % (reason, me))


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
