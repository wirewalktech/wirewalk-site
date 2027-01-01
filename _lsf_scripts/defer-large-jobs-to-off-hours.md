---
layout: script
title: "Start large LSF jobs only outside business hours"
seo_title: "Start large LSF jobs only outside business hours"
description: "LSF esub that gives jobs above a slot count a begin time at the end of the working day when they are submitted during weekday business hours."
summary: "Reserving slots for one very large job during the day idles hosts just when short and interactive work is busiest. This esub lets big jobs queue at any time but not start before the evening."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "LSF esub"
code_language: bash
filename: "defer-large-jobs-to-off-hours.sh"
download: /assets/lsf-scripts/defer-large-jobs-to-off-hours.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf run large jobs at night", "lsf esub begin time", "lsf DISPATCH_WINDOW by job size", "lsf business hours policy"]
related:
  - { slug: cap-deferred-start-time, title: "Limit how far ahead LSF jobs can be scheduled to start" }
  - { slug: hold-jobs-crossing-maintenance, title: "Keep LSF jobs from running into a maintenance window" }
  - { slug: cap-slots-per-job, title: "Cap the slots a single LSF job can request" }
  - { slug: cap-user-priority, title: "Cap the priority users can give their own LSF jobs" }
  - { slug: restrict-submit-hosts, title: "Allow LSF job submission only from login hosts" }
---
{% raw %}
## What it does

- Ignores jobs at or below BIG_JOB_SLOTS and jobs that already have a begin time.
- Checks whether the current time falls inside the weekday busy window.
- If so, sets LSB_SUB_BEGIN_TIME to today's end of the window and tells the user.

## The script

[Download defer-large-jobs-to-off-hours.sh](/assets/lsf-scripts/defer-large-jobs-to-off-hours.sh){: .download-link} 67 lines, Bash.

```bash
#!/bin/bash
# defer-large-jobs-to-off-hours.sh - Start large LSF jobs only outside business hours
#
# Reserving slots for one very large job during the day idles hosts just when
# short and interactive work is busiest. This esub lets big jobs queue at any
# time but not start before the evening.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Jobs with more slots than this are deferred.
BIG_JOB_SLOTS=512
# Start of the busy window, local time, 24h.
BUSY_START_HOUR=8
# End of the busy window.
BUSY_END_HOUR=18
# Space-separated queues never deferred.
EXEMPT_QUEUES="priority"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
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
n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) exit 0 ;; esac
[ "${n:-1}" -le "$BIG_JOB_SLOTS" ] && exit 0
[ -n "$(parm LSB_SUB_BEGIN_TIME)" ] && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
dow=$(date +%u)          # 1 = Monday ... 7 = Sunday
hour=$(date +%H)
hour=${hour#0}
[ "$dow" -ge 6 ] && exit 0
if [ "${hour:-0}" -lt "$BUSY_START_HOUR" ] || [ "${hour:-0}" -ge "$BUSY_END_HOUR" ]; then
    exit 0
fi
midnight=$(date -d "today 00:00" +%s)
begin=$((midnight + BUSY_END_HOUR * 3600))
modify LSB_SUB_BEGIN_TIME "$begin"
echo "Jobs above $BIG_JOB_SLOTS slots start after ${BUSY_END_HOUR}:00 on weekdays;" \
    "begin time set accordingly." >&2
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `BIG_JOB_SLOTS` | `512` | Jobs with more slots than this are deferred. |
| `BUSY_START_HOUR` | `8` | Start of the busy window, local time, 24h. |
| `BUSY_END_HOUR` | `18` | End of the busy window. |
| `EXEMPT_QUEUES` | `priority` | Space-separated queues never deferred. |

## Install

```
cp defer-large-jobs-to-off-hours.sh $LSF_SERVERDIR/esub.nightly
chmod 755 $LSF_SERVERDIR/esub.nightly
# per job:        bsub -a nightly ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="nightly"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- Uses GNU date (date -d). The time zone is that of the submission host.
- A queue-level DISPATCH_WINDOW applies the same idea to a whole queue; the esub does it by job size.

{% endraw %}
