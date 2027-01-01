# kill-idle-interactive-jobs.py - End idle interactive PBS jobs
#
# Interactive sessions left at a shell prompt overnight hold resources that
# nobody is using. This hook watches each interactive job's CPU time and ends
# sessions that have not advanced for a configurable period.
#
# Hook event: exechost_periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Seconds without CPU progress before a session is ended.
IDLE_LIMIT_SECONDS = 7200
# CPU seconds that count as activity between two checks.
MIN_CPU_DELTA = 2
# Where per-job progress is remembered.
STATE_FILE = '/var/spool/pbs/mom_priv/idle_interactive.json'
# Log idle sessions without deleting them.
DRY_RUN = False
# ------------------------------------------------------------ END CONFIG


def main(e):
    now = time.time()
    try:
        with open(STATE_FILE) as fh:
            state = json.load(fh)
    except (IOError, OSError, ValueError):
        state = {}
    new_state = {}
    for jid in e.job_list.keys():
        job = e.job_list[jid]
        if not job.interactive or not job.in_ms_mom():
            continue
        try:
            cput = int(job.resources_used["cput"] or 0)
        except Exception:
            cput = 0
        last_cput, since = state.get(jid, [cput, now])
        if cput - last_cput >= MIN_CPU_DELTA:
            last_cput, since = cput, now
        new_state[jid] = [last_cput, since]
        if now - since > IDLE_LIMIT_SECONDS:
            pbs.logjobmsg(jid, "%s: interactive job idle for %d s%s"
                          % (e.hook_name, now - since,
                             "" if DRY_RUN else ", deleting"))
            if not DRY_RUN:
                job.delete()
    with open(STATE_FILE, "w") as fh:
        json.dump(new_state, fh)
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
