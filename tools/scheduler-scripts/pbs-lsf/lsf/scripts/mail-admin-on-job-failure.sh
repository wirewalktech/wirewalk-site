#!/bin/bash
# mail-admin-on-job-failure.sh - Mail LSF admins when jobs end with chosen exit codes
#
# Some exit codes point at the platform rather than the user's program: a
# wrapper that could not reach the license server, a filesystem error, a bus
# error. Hearing about the first one beats finding a hundred failed jobs in
# the morning.
#
# Kind: LSF post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated exit codes that should raise a mail.
WATCH_CODES="75 99 135"
# Recipient.
MAIL_TO="hpc-admins@example.org"
# sendmail binary.
SENDMAIL="/usr/sbin/sendmail"
# Seconds between mails from one host.
MIN_INTERVAL=600
# Per-host file holding the time of the last mail.
STAMP_FILE="/var/tmp/lsf_failure_mail.stamp"
# ------------------------------------------------------------ END CONFIG

stat=${LSB_JOBEXIT_STAT:-0}
case "$stat" in ''|*[!0-9]*) exit 0 ;; esac
code=$stat
# A raw wait status carries the exit code in the high byte.
[ "$stat" -gt 255 ] && code=$((stat / 256))
case " $WATCH_CODES " in *" $code "*) ;; *) exit 0 ;; esac
now=$(date +%s)
last=$(cat "$STAMP_FILE" 2>/dev/null)
case "$last" in ''|*[!0-9]*) last=0 ;; esac
[ $((now - last)) -lt "$MIN_INTERVAL" ] && exit 0
echo "$now" > "$STAMP_FILE" 2>/dev/null
{
    echo "To: $MAIL_TO"
    echo "Subject: LSF job ${LSB_JOBID:-?} ended with exit code $code on $(hostname)"
    echo
    echo "job:    ${LSB_JOBID:-?} index ${LSB_JOBINDEX:-0}"
    echo "user:   $(id -un)"
    echo "queue:  ${LSB_QUEUE:-?}"
    echo "hosts:  ${LSB_MCPU_HOSTS:-?}"
    echo "status: $stat (exit code $code)"
} | "$SENDMAIL" -t 2>/dev/null
exit 0
