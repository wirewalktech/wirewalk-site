# clean-user-files-in-tmp.py - Clean a user's /tmp and /dev/shm files after PBS jobs
#
# Files left in /dev/shm consume memory until the node reboots, and /tmp fills
# until jobs fail. This hook clears a user's files when their last process on
# the node is gone, so concurrent jobs of the same user are not disturbed.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pwd
import shutil
import pbs

# ---------------------------------------------------------------- CONFIG
# Directories to clean.
CLEAN_DIRS = ['/tmp', '/dev/shm', '/var/tmp']
# Location of procfs.
PROC = '/proc'
# Never clean files of users below this UID.
MIN_UID = 1000
# ------------------------------------------------------------ END CONFIG


def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]


def _has_processes(uid):
    for pid in os.listdir(PROC):
        if pid.isdigit() and int(pid) != os.getpid():
            try:
                if os.stat(os.path.join(PROC, pid)).st_uid == uid:
                    return True
            except OSError:
                pass
    return False


def main(e):
    try:
        uid = pwd.getpwnam(_owner(e.job)).pw_uid
    except KeyError:
        e.accept()
    if uid < MIN_UID or _has_processes(uid):
        e.accept()
    removed = 0
    for top in CLEAN_DIRS:
        try:
            names = os.listdir(top)
        except OSError:
            continue
        for name in names:
            path = os.path.join(top, name)
            try:
                if os.lstat(path).st_uid != uid:
                    continue
                if os.path.isdir(path) and not os.path.islink(path):
                    shutil.rmtree(path)
                else:
                    os.unlink(path)
                removed += 1
            except OSError:
                pass
    if removed:
        pbs.logjobmsg(str(e.job.id), "%s: removed %d leftover entries"
                      % (e.hook_name, removed))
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
