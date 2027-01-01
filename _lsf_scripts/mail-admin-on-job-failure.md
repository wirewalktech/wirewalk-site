---
layout: script
title: "Mail LSF admins when jobs end with chosen exit codes"
seo_title: "Mail LSF admins when jobs end with chosen exit codes"
description: "LSF post-exec script that mails the administrators when a job ends with one of a list of exit codes that indicate infrastructure faults, rate-limited."
summary: "Some exit codes point at the platform rather than the user's program: a wrapper that could not reach the license server, a filesystem error, a bus error. Hearing about the first one beats finding a hundred failed jobs in the morning."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: audit-notify
category_title: "Audit logging and notifications"
kind_label: "LSF post-exec"
code_language: bash
filename: "mail-admin-on-job-failure.sh"
download: /assets/lsf-scripts/mail-admin-on-job-failure.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf notify admin job failure", "lsf post-exec mail", "lsf exit code alert", "lsf REQUEUE_EXIT_VALUES notify"]
related:
  - { slug: write-job-end-record, title: "Write a JSON record when each LSF job ends" }
  - { slug: check-filesystems-pre-exec, title: "Check required filesystems in an LSF pre-exec" }
  - { slug: close-hosts-on-failed-health, title: "Close LSF hosts that fail a health check and reopen them" }
  - { slug: log-submissions-as-json, title: "Log every LSF submission, accepted or failed, to syslog" }
  - { slug: block-exclusive-jobs, title: "Block bsub -x exclusive jobs outside chosen LSF queues" }
---
{% raw %}
## What it does

- Converts the exit status LSF provides into an exit code, handling both raw wait status and plain codes.
- Checks the code against WATCH_CODES.
- Mails a short report through sendmail, at most once per host in any MIN_INTERVAL seconds.

## The script

[Download mail-admin-on-job-failure.sh](/assets/lsf-scripts/mail-admin-on-job-failure.sh){: .download-link} 47 lines, Bash.

```bash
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
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `WATCH_CODES` | `75 99 135` | Space-separated exit codes that should raise a mail. |
| `MAIL_TO` | `hpc-admins@example.org` | Recipient. |
| `SENDMAIL` | `/usr/sbin/sendmail` | sendmail binary. |
| `MIN_INTERVAL` | `600` | Seconds between mails from one host. |
| `STAMP_FILE` | `/var/tmp/lsf_failure_mail.stamp` | Per-host file holding the time of the last mail. |

## Install

```
cp mail-admin-on-job-failure.sh /shared/lsf/scripts/mail-admin-on-job-failure.sh && chmod 755 /shared/lsf/scripts/mail-admin-on-job-failure.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
POST_EXEC = /shared/lsf/scripts/mail-admin-on-job-failure.sh
badmin reconfig
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- The exit codes are a site convention; nothing in LSF sets 75 or 99. REQUEUE_EXIT_VALUES in the queue is the place to make LSF retry such jobs.
- An exit code of 0 to 255 that arrives as a plain number cannot be told apart from a small raw wait status; on versions that pass the raw status, signals below 256 are treated as codes.

{% endraw %}
