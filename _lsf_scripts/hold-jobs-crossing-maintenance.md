---
layout: script
title: "Keep LSF jobs from running into a maintenance window"
seo_title: "Keep LSF jobs from running into a maintenance window"
description: "LSF esub that compares a job's run limit with planned maintenance windows from a file and delays its begin time until after a window it would overlap."
summary: "Jobs still running when maintenance begins have to be killed. This esub checks each submission against a file of planned windows and makes jobs that could not finish in time start after the window."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: reservations-maintenance
category_title: "Reservations and maintenance windows"
kind_label: "LSF esub"
code_language: bash
filename: "hold-jobs-crossing-maintenance.sh"
download: /assets/lsf-scripts/hold-jobs-crossing-maintenance.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf maintenance window jobs", "lsf system reservation maintenance", "lsf esub begin time maintenance", "lsf drain before maintenance"]
related:
  - { slug: submission-freeze-switch, title: "Freeze LSF job submission with a flag file" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large LSF jobs only outside business hours" }
  - { slug: cap-deferred-start-time, title: "Limit how far ahead LSF jobs can be scheduled to start" }
  - { slug: require-single-host-span, title: "Keep LSF jobs in the SMP queue on one host" }
---
{% raw %}
## What it does

- Reads windows as start and end epoch seconds from a text file.
- Computes when the job could end if it started now, using its run limit or an assumed one.
- If that crosses a window, sets LSB_SUB_BEGIN_TIME to the window's end and tells the user, or rejects when REJECT is 1.

## The script

[Download hold-jobs-crossing-maintenance.sh](/assets/lsf-scripts/hold-jobs-crossing-maintenance.sh){: .download-link} 76 lines, Bash.

```bash
#!/bin/bash
# hold-jobs-crossing-maintenance.sh - Keep LSF jobs from running into a maintenance window
#
# Jobs still running when maintenance begins have to be killed. This esub
# checks each submission against a file of planned windows and makes jobs that
# could not finish in time start after the window.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Lines of 'start_epoch end_epoch [comment]'.
WINDOWS_FILE="/shared/lsf/site/maintenance_windows"
# Run limit assumed for jobs that have none.
ASSUMED_MINUTES=1440
# Set to 1 to reject instead of delaying the job.
REJECT=0
# Space-separated queues allowed to run during maintenance.
EXEMPT_QUEUES="admin"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}
# Reject the job. An esub that aborts must not write to the modify files.
reject() {
    echo "$*" >&2
    exit "${LSB_SUB_ABORT_VALUE:-97}"
}
# Change one bsub option for this job.
modify() {
    if printf '%s' "$2" | grep -Eq '^(Y|N|SUB_RESET|[0-9]+)$'; then
        echo "$1=$2" >> "$LSB_SUB_MODIFY_FILE"
    else
        echo "$1=\"$2\"" >> "$LSB_SUB_MODIFY_FILE"
    fi
}
# bmod and brestart also run esubs; their parameter file holds only the
# options being changed, so "option is missing" checks must skip them.
is_bmod() {
    [ "$(parm LSB_SUB_MODIFY)" = "Y" ] || [ "$(parm LSB_SUB_RESTART)" = "Y" ]
}
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

is_bmod && exit 0
[ -r "$WINDOWS_FILE" ] || exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
limit_s=$(parm LSB_SUB_RLIMIT_RUN)
case "$limit_s" in ''|*[!0-9]*) limit_s=$((ASSUMED_MINUTES * 60)) ;; esac
now=$(date +%s)
begin=$(parm LSB_SUB_BEGIN_TIME)
case "$begin" in ''|*[!0-9]*) begin=$now ;; esac
end=$((begin + limit_s))
while read -r start stop _; do
    case "$start$stop" in ''|*[!0-9]*) continue ;; esac
    if [ "$begin" -lt "$stop" ] && [ "$end" -gt "$start" ]; then
        when=$(date -d "@$start" '+%Y-%m-%d %H:%M' 2>/dev/null || echo "epoch $start")
        if [ "$REJECT" = 1 ]; then
            reject "This job could run into maintenance starting $when." \
                "Shorten the run limit or submit afterwards."
        fi
        modify LSB_SUB_BEGIN_TIME "$stop"
        echo "Job would run into maintenance starting $when; it will start afterwards." >&2
        exit 0
    fi
done < "$WINDOWS_FILE"
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `WINDOWS_FILE` | `/shared/lsf/site/maintenance_windows` | Lines of 'start_epoch end_epoch [comment]'. |
| `ASSUMED_MINUTES` | `1440` | Run limit assumed for jobs that have none. |
| `REJECT` | `0` | Set to 1 to reject instead of delaying the job. |
| `EXEMPT_QUEUES` | `admin` | Space-separated queues allowed to run during maintenance. |

## Install

```
cp hold-jobs-crossing-maintenance.sh $LSF_SERVERDIR/esub.maint
chmod 755 $LSF_SERVERDIR/esub.maint
# per job:        bsub -a maint ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="maint"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The check is made at submission. A job submitted long before the window with a short run limit passes, and may still be pending when the window arrives; a system advance reservation over the window is what stops dispatch.
- Uses GNU date to format the message.

{% endraw %}
