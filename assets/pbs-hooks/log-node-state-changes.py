# log-node-state-changes.py - Log PBS node state transitions
#
# pbsnodes shows what state a node is in now, not when it went down or how
# often it flaps. This hook keeps a timeline of state changes that you can
# graph or search.
#
# Hook event: modifyvnode
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/node_states.jsonl'
# Skip changes that only involve job-busy, job-exclusive and resv-exclusive
# bits.
IGNORE_BUSY_TRANSITIONS = True
# ------------------------------------------------------------ END CONFIG


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def main(e):
    new, old = e.vnode, e.vnode_o
    before, after = int(old.state or 0), int(new.state or 0)
    if IGNORE_BUSY_TRANSITIONS:
        busy = (pbs.ND_STATE_JOBBUSY | pbs.ND_STATE_JOB_EXCLUSIVE |
                pbs.ND_STATE_RESV_EXCLUSIVE)
        before, after = before & ~busy, after & ~busy
    if before == after:
        e.accept()
    _append(LOG_FILE, {"ts": int(time.time()), "node": str(new.name),
                       "from": old.extract_state_strs(),
                       "to": new.extract_state_strs(),
                       "comment": str(new.comment or "")})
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
