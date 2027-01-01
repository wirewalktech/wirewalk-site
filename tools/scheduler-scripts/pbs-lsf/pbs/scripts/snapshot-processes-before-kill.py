# snapshot-processes-before-kill.py - Save a process snapshot before PBS kills a job
#
# When a job is killed at its walltime the user asks what it was doing, and by
# then the processes are gone. This hook saves a ps listing of the user's
# processes at the moment PBS is about to terminate the job.
#
# Hook event: execjob_preterm
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Directory for snapshot files (on each node, or shared).
SNAPSHOT_DIR = '/var/spool/pbs/site/preterm'
# Path to ps.
PS = '/bin/ps'
# ------------------------------------------------------------ END CONFIG


def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]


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
    user = _owner(job)
    rc, out = _run([PS, "-u", user, "-o", "pid,ppid,stat,etime,pcpu,rss,args"], 10)
    try:
        if not os.path.isdir(SNAPSHOT_DIR):
            os.makedirs(SNAPSHOT_DIR, 0o750)
        name = "%s.%s.txt" % (job.id, pbs.get_local_nodename())
        with open(os.path.join(SNAPSHOT_DIR, name), "w") as fh:
            fh.write(out if rc == 0 else "ps failed: %s\n" % out)
    except (IOError, OSError) as exc:
        pbs.logjobmsg(str(job.id), "%s: cannot save snapshot: %s" % (e.hook_name, exc))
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
