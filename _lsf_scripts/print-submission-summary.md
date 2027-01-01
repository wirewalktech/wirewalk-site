---
layout: script
title: "Tell LSF users where their job actually went"
seo_title: "Tell LSF users where their job actually went"
description: "LSF epsub that prints a short summary after bsub: the final queue, including changes made by esubs, and the run limit and slots the job was queued with."
summary: "When esubs route jobs and fill in defaults, what is queued is not what the user typed. A one-line summary after submission shows the final queue and limits, which saves a round of bjobs -l and support tickets."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: audit-notify
category_title: "Audit logging and notifications"
kind_label: "LSF epsub"
code_language: bash
filename: "print-submission-summary.sh"
download: /assets/lsf-scripts/print-submission-summary.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf epsub print message", "lsf show final queue after bsub", "lsf esub changed my queue", "lsf submission summary"]
related:
  - { slug: log-submissions-as-json, title: "Log every LSF submission, accepted or failed, to syslog" }
  - { slug: route-by-run-limit, title: "Route LSF jobs to short, normal or long queues by run limit" }
  - { slug: default-run-limit-by-queue, title: "Set a default LSF run limit per queue" }
  - { slug: audit-job-start-eexec, title: "Log LSF job starts on the execution host with eexec" }
  - { slug: restrict-host-selection, title: "Stop LSF users pinning jobs to specific hosts" }
---
{% raw %}
## What it does

- Does nothing for failed submissions, which bsub already reports.
- Compares the queue the user asked for with the final queue that LSF passes to the epsub.
- Prints one line with the job ID, queue, slots and run limit, and notes when the queue was changed.

## The script

[Download print-submission-summary.sh](/assets/lsf-scripts/print-submission-summary.sh){: .download-link} 42 lines, Bash.

```bash
#!/bin/bash
# print-submission-summary.sh - Tell LSF users where their job actually went
#
# When esubs route jobs and fill in defaults, what is queued is not what the
# user typed. A one-line summary after submission shows the final queue and
# limits, which saves a round of bjobs -l and support tickets.
#
# Kind: LSF epsub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Users can set this environment variable to 1 to suppress the summary.
QUIET_VAR="SITE_SUBMIT_QUIET"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}

job_id=${LSB_SUB_JOB_ID:--1}
[ "$job_id" = "-1" ] && exit 0
eval "quiet=\${$QUIET_VAR:-0}"
# shellcheck disable=SC2154
[ "$quiet" = 1 ] && exit 0
asked=$(parm LSB_SUB_QUEUE)
final=${LSB_SUB_JOB_QUEUE:-$asked}
slots=$(parm LSB_SUB_NUM_PROCESSORS)
limit=$(parm LSB_SUB_RLIMIT_RUN)
line="Job $job_id: queue ${final:-default}, ${slots:-1} slot(s)"
case "$limit" in
    ''|*[!0-9]*) line="$line, no run limit" ;;
    *) line="$line, run limit $((limit / 60)) min" ;;
esac
if [ -n "$asked" ] && [ -n "$final" ] && [ "$asked" != "$final" ]; then
    line="$line (queue changed from $asked by site policy)"
fi
echo "$line" >&2
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `QUIET_VAR` | `SITE_SUBMIT_QUIET` | Users can set this environment variable to 1 to suppress the summary. |

## Install

```
cp print-submission-summary.sh $LSF_SERVERDIR/epsub.subinfo
chmod 755 $LSF_SERVERDIR/epsub.subinfo
# per job:        bsub -a subinfo ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="subinfo"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- The parameter file an epsub sees is a separate copy; whether it reflects values changed by esubs is not stated in the documentation, so the queue comparison relies on the final queue variable, and slots and run limit may show the values as typed.

{% endraw %}
