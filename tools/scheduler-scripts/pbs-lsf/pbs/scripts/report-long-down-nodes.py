# report-long-down-nodes.py - Send a daily digest of PBS nodes that stay down
#
# Nodes go offline for a quick fix and are forgotten, and capacity quietly
# shrinks. A daily list of long-unavailable nodes, with the comment that
# explains each, keeps them from being lost.
#
# Hook event: periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# How long a node must have been unavailable to be listed.
MIN_HOURS = 24
# Recipient.
MAIL_TO = 'hpc-admins@example.org'
# Path to the sendmail binary on the server host.
SENDMAIL = '/usr/sbin/sendmail'
# Remembers the day the last digest was sent.
STATE_FILE = '/var/spool/pbs/site/down_nodes_digest.state'
# ------------------------------------------------------------ END CONFIG


def _mail(subject, body):
    """Send a plain-text mail through the local sendmail binary."""
    msg = "To: %s\nSubject: %s\n\n%s\n" % (MAIL_TO, subject, body)
    try:
        subprocess.run([SENDMAIL, "-t"], input=msg, universal_newlines=True,
                       timeout=20, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
    except Exception as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot send mail: %s" % exc)


def main(e):
    now = time.time()
    today = time.strftime("%Y-%m-%d", time.localtime(now))
    try:
        with open(STATE_FILE) as fh:
            if fh.read().strip() == today:
                e.accept()
    except (IOError, OSError):
        pass
    bad = pbs.ND_STATE_DOWN | pbs.ND_STATE_OFFLINE
    lines = []
    for vn in pbs.server().vnodes():
        if not int(vn.state or 0) & bad:
            continue
        changed = int(vn.last_state_change_time or 0)
        hours = (now - changed) / 3600.0 if changed else None
        if hours is None or hours >= MIN_HOURS:
            lines.append("%-16s %-28s %8s h  %s" % (
                vn.name, ",".join(s.replace("ND_STATE_", "").lower()
                                  for s in vn.extract_state_strs()),
                "?" if hours is None else "%.0f" % hours, vn.comment or ""))
    if lines:
        _mail("PBS: %d node(s) unavailable for over %d hours" % (len(lines), MIN_HOURS),
              "\n".join(sorted(lines)))
    try:
        with open(STATE_FILE, "w") as fh:
            fh.write(today + "\n")
    except (IOError, OSError):
        pass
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
