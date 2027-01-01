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
