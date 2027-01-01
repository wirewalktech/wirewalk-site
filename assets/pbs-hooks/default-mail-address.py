# default-mail-address.py - Set a deliverable mail address on PBS jobs
#
# When a job requests mail but gives no address, PBS sends to the job owner at
# the submission host, which usually bounces on a cluster. This hook fills in
# an address that works.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Domain appended to the user name.
MAIL_DOMAIN = 'example.org'
# Optional file of 'user address' lines that overrides the domain rule.
ALIAS_FILE = ''
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    points = str(job.Mail_Points) if job.Mail_Points else ""
    if not points or points == "n" or job.Mail_Users:
        e.accept()
    addr = "%s@%s" % (e.requestor, MAIL_DOMAIN)
    if ALIAS_FILE:
        try:
            with open(ALIAS_FILE) as fh:
                for line in fh:
                    parts = line.split()
                    if len(parts) == 2 and parts[0] == e.requestor:
                        addr = parts[1]
        except (IOError, OSError):
            pass
    job.Mail_Users = addr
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
