#!/bin/bash
# cap-run-limit-by-queue.sh - Cap the LSF run limit per queue with a clear message
#
# When a run limit exceeds the queue's RUNLIMIT, bsub answers with a one-line
# error that does not say what the limit is. This esub applies the same limits
# from one table and names the queue to use instead.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queue:minutes pairs.
MAX_MINUTES="short:120 normal:2880 long:10080"
# Limit for queues not listed and for jobs submitted without -q.
DEFAULT_MAX_MINUTES=2880
# Queue named in the message as the place for long jobs.
LONGEST_QUEUE="long"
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
# Look up KEY in a "key:value key:value" table, else print the default.
lookup() {
    for kv in $1; do
        if [ "${kv%%:*}" = "$2" ]; then echo "${kv#*:}"; return; fi
    done
    echo "$3"
}

limit_s=$(parm LSB_SUB_RLIMIT_RUN)
[ -z "$limit_s" ] && exit 0
case "$limit_s" in *[!0-9]*) exit 0 ;; esac   # SUB_RESET or unexpected value
queue=$(parm LSB_SUB_QUEUE)
max_min=$(lookup "$MAX_MINUTES" "$queue" "$DEFAULT_MAX_MINUTES")
if [ "$limit_s" -gt $((max_min * 60)) ]; then
    reject "Run limit of $((limit_s / 60)) minutes exceeds the ${max_min}-minute" \
        "limit of queue '${queue:-default}'. Longer jobs go to queue '$LONGEST_QUEUE'."
fi
exit 0
