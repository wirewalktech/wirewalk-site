# mail-admin-on-abnormal-job-exit.py - Mail admins when PBS jobs end with system-level errors
#
# Negative exit statuses mean PBS itself could not start or finish the job: a
# failed prologue, a stage-in error, a MoM that went away. These point to node
# problems, and hearing about the first one beats finding a hundred failed
# jobs in the morning.
#
# Hook event: jobobit
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Recipient.
MAIL_TO = 'hpc-admins@example.org'
# Path to the sendmail binary on the server host.
SENDMAIL = '/usr/sbin/sendmail'
# Upper bound on mails in any clock hour.
MAX_MAILS_PER_HOUR = 10
# Where the hourly counter is kept.
STATE_FILE = '/var/spool/pbs/site/abnormal_exit_mail.state'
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


def _allowed():
    hour = int(time.time() // 3600)
    count = 0
    try:
        with open(STATE_FILE) as fh:
            saved_hour, saved_count = fh.read().split()
            if int(saved_hour) == hour:
                count = int(saved_count)
    except (IOError, OSError, ValueError):
        pass
    if count >= MAX_MAILS_PER_HOUR:
        return False
    try:
        with open(STATE_FILE, "w") as fh:
            fh.write("%d %d\n" % (hour, count + 1))
    except (IOError, OSError):
        pass
    return True


def main(e):
    job = e.job
    if job.Exit_status is None or int(job.Exit_status) >= 0:
        e.accept()
    if _allowed():
        _mail("PBS job %s ended with status %s" % (job.id, job.Exit_status),
              "job: %s\nowner: %s\nqueue: %s\nexit status: %s\nexec_host: %s\n"
              % (job.id, job.Job_Owner, job.queue, job.Exit_status, job.exec_host))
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
