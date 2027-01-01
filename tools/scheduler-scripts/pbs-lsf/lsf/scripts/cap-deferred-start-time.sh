#!/bin/bash
# cap-deferred-start-time.sh - Limit how far ahead LSF jobs can be scheduled to start
#
# Jobs parked months ahead with -b count against pending limits, outlive the
# environment they were written for and are usually forgotten. This esub
# bounds the deferral window.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Furthest ahead a job may be deferred with bsub -b.
MAX_DEFER_DAYS=14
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

begin=$(parm LSB_SUB_BEGIN_TIME)
[ -z "$begin" ] && exit 0
case "$begin" in *[!0-9]*) exit 0 ;; esac
now=$(date +%s)
if [ "$begin" -gt $((now + MAX_DEFER_DAYS * 86400)) ]; then
    reject "Begin time is more than $MAX_DEFER_DAYS days ahead. Submit closer to the date."
fi
exit 0
