# remove-leftover-containers.py - Remove containers a PBS job left running
#
# Containers started through a daemon-based runtime are children of the
# daemon, not of the job, so they keep running after PBS has cleaned up the
# job's own processes. This hook removes them by label.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Container CLI: docker or podman.
RUNTIME = '/usr/bin/docker'
# Label your launch wrapper puts on containers, with the job ID as value.
LABEL = 'pbs_jobid'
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


def main(e):
    jid = str(e.job.id)
    rc, out = _run([RUNTIME, "ps", "-a", "-q", "--filter",
                    "label=%s=%s" % (LABEL, jid)], 30)
    if rc != 0:
        e.accept()
    ids = out.split()
    for cid in ids:
        _run([RUNTIME, "rm", "-f", cid], 30)
    if ids:
        pbs.logjobmsg(jid, "%s: removed %d leftover container(s)"
                      % (e.hook_name, len(ids)))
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
