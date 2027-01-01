# restrict-mail-domains.py - Restrict PBS job mail to approved domains
#
# qsub -M accepts any address, which turns a job array with mail enabled into
# a way to flood an external mailbox from your mail relay. This hook limits
# recipients to your own domains.
#
# Hook event: queuejob,modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Mail domains jobs may send to (subdomains are included).
ALLOWED_DOMAINS = ['example.org']
# Accept addresses without a domain.
ALLOW_LOCAL = True
# Most addresses per job.
MAX_RECIPIENTS = 3
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or not e.job.Mail_Users:
        e.accept()
    addrs = [a.strip() for a in str(e.job.Mail_Users).split(",") if a.strip()]
    if len(addrs) > MAX_RECIPIENTS:
        e.reject("Too many mail recipients (%d, limit %d)." % (len(addrs), MAX_RECIPIENTS))
    for addr in addrs:
        if "@" not in addr:
            if ALLOW_LOCAL:
                continue
            e.reject("Mail address '%s' has no domain." % addr)
        domain = addr.rsplit("@", 1)[1].lower()
        if not any(domain == d or domain.endswith("." + d) for d in ALLOWED_DOMAINS):
            e.reject("Job mail to '%s' is not allowed; use an address at %s."
                     % (addr, " or ".join(ALLOWED_DOMAINS)))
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
