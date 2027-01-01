# kill-stray-user-processes.py - Kill processes a PBS job left behind on the node
#
# Daemonized helpers and background tasks can outlive the job that started
# them and steal CPU and memory from the next job on the node. This hook
# removes whatever still belongs to the job that just ended.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pwd
import signal
import pbs

# ---------------------------------------------------------------- CONFIG
# Location of procfs.
PROC = '/proc'
# Never touch processes of users below this UID.
MIN_UID = 1000
# Log what would be killed without killing it.
DRY_RUN = False
# ------------------------------------------------------------ END CONFIG


def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]


def _env_jobid(pid):
    try:
        with open(os.path.join(PROC, pid, "environ"), "rb") as fh:
            for item in fh.read().split(b"\0"):
                if item.startswith(b"PBS_JOBID="):
                    return item.split(b"=", 1)[1].decode("ascii", "replace")
    except (IOError, OSError):
        pass
    return None


def main(e):
    job = e.job
    jid = str(job.id)
    try:
        uid = pwd.getpwnam(_owner(job)).pw_uid
    except KeyError:
        e.accept()
    if uid < MIN_UID:
        e.accept()
    victims = []
    for pid in os.listdir(PROC):
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        try:
            if os.stat(os.path.join(PROC, pid)).st_uid != uid:
                continue
        except OSError:
            continue
        if _env_jobid(pid) == jid:
            victims.append(int(pid))
    for pid in victims:
        if not DRY_RUN:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
    if victims:
        pbs.logjobmsg(jid, "%s: %s leftover processes: %s"
                      % (e.hook_name, "found" if DRY_RUN else "killed",
                         " ".join(str(p) for p in victims)))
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
