#!/bin/bash
# cap-interactive-run-limit.sh - Cap and default the run limit of interactive LSF jobs
#
# Interactive sessions get left open and idle, holding slots or GPUs for days.
# This esub bounds how long an interactive session may ask for and fills in a
# short default when none is given.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Run limit for interactive jobs that give none.
DEFAULT_MINUTES=60
# Longest interactive session.
MAX_MINUTES=480
# Longest interactive session that holds GPUs.
MAX_GPU_MINUTES=240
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

[ "$(parm LSB_SUB_INTERACTIVE)" = "Y" ] || exit 0
limit_s=$(parm LSB_SUB_RLIMIT_RUN)
case "$limit_s" in *[!0-9]*) exit 0 ;; esac
max=$MAX_MINUTES
kind=""
if [ -n "$(parm LSB_SUB4_GPU_REQ)" ]; then
    max=$MAX_GPU_MINUTES
    kind="GPU "
fi
if [ -z "$limit_s" ]; then
    default=$DEFAULT_MINUTES
    [ "$default" -gt "$max" ] && default=$max
    modify LSB_SUB_RLIMIT_RUN $((default * 60))
    exit 0
fi
if [ "$limit_s" -gt $((max * 60)) ]; then
    reject "Interactive ${kind}sessions are limited to $max minutes; submit longer work as a batch job."
fi
exit 0
