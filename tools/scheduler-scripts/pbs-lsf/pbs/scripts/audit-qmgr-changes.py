# audit-qmgr-changes.py - Audit qmgr configuration changes on the PBS server
#
# A queue limit changes and nobody remembers who did it or what it was before.
# This hook records every configuration command the server processes, so
# changes can be traced and reviewed.
#
# Hook event: management
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/qmgr_audit.jsonl'
# Commands not worth recording.
SKIP_COMMANDS = ['MGR_CMD_LIST', 'MGR_CMD_PRINT']
# ------------------------------------------------------------ END CONFIG


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def main(e):
    m = e.management
    cmd = pbs.REVERSE_MGR_CMDS.get(m.cmd, str(m.cmd))
    if cmd in SKIP_COMMANDS:
        e.accept()
    attrs = []
    for a in m.attribs or []:
        name = a.name if not a.resource else "%s.%s" % (a.name, a.resource)
        attrs.append({"name": name, "value": str(a.value),
                      "op": pbs.REVERSE_BATCH_OPS.get(a.op, str(a.op))})
    _append(LOG_FILE, {
        "ts": int(time.time()), "by": e.requestor, "from_host": e.requestor_host,
        "cmd": cmd, "objtype": pbs.REVERSE_MGR_OBJS.get(m.objtype, str(m.objtype)),
        "objname": str(m.objname), "reply_code": m.reply_code, "attribs": attrs})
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
