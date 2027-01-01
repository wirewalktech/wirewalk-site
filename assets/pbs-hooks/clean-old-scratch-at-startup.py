# clean-old-scratch-at-startup.py - Remove stale scratch directories when PBS MoM starts
#
# When a node crashes or MoM is killed, the end-of-job cleanup never runs and
# scratch directories pile up. This hook sweeps old ones each time MoM starts.
#
# Hook event: exechost_startup
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import shutil
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Node-local directory that holds per-job directories.
SCRATCH_ROOT = '/local/scratch'
# Only remove directories not modified for this long. Keep it above your
# longest walltime.
MAX_AGE_DAYS = 14
# Entry names never removed.
KEEP = ['lost+found']
# ------------------------------------------------------------ END CONFIG


def main(e):
    removed = 0
    cutoff = time.time() - MAX_AGE_DAYS * 86400
    try:
        names = os.listdir(SCRATCH_ROOT)
    except OSError:
        e.accept()
    for name in names:
        path = os.path.join(SCRATCH_ROOT, name)
        if name in KEEP or os.path.islink(path) or not os.path.isdir(path):
            continue
        try:
            if os.stat(path).st_mtime < cutoff:
                shutil.rmtree(path)
                removed += 1
        except OSError:
            pass
    if removed:
        pbs.logmsg(pbs.LOG_DEBUG, "%s: removed %d stale scratch directories"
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
