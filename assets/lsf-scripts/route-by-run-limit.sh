#!/bin/bash
# route-by-run-limit.sh - Route LSF jobs to short, normal or long queues by run limit
#
# Most users submit everything to the default queue, so five-minute jobs wait
# behind two-day ones even where a short queue exists. This esub sorts jobs by
# run limit at submission.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated maxminutes:queue pairs, shortest first.
TIERS="120:short 2880:normal 10080:long"
# Queue name that means 'choose for me'.
ROUTING_QUEUE="auto"
# Queue for jobs submitted without -W.
NO_LIMIT_QUEUE="short"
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

is_bmod && exit 0
queue=$(parm LSB_SUB_QUEUE)
if [ -n "$queue" ] && [ "$queue" != "$ROUTING_QUEUE" ]; then
    exit 0
fi
limit_s=$(parm LSB_SUB_RLIMIT_RUN)
case "$limit_s" in *[!0-9]*) limit_s="" ;; esac
if [ -z "$limit_s" ]; then
    modify LSB_SUB_QUEUE "$NO_LIMIT_QUEUE"
    exit 0
fi
last=0
for tier in $TIERS; do
    last=${tier%%:*}
    if [ "$limit_s" -le $((last * 60)) ]; then
        modify LSB_SUB_QUEUE "${tier#*:}"
        exit 0
    fi
done
reject "Run limit of $((limit_s / 60)) minutes is longer than any queue allows ($last)."
