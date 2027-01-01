#!/bin/bash
# cap-memory-limit.sh - Reject LSF memory limits larger than any host
#
# A job that asks for more memory than any host has never starts, and its
# pending reason is easy to miss. This esub compares the -M value with what
# the cluster can offer.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Size in KB of one unit of the -M value as it appears in the parameter file.
# 1 if LSF_UNIT_FOR_LIMITS is unset (KB), 1024 for MB, 1048576 for GB.
LIMIT_UNIT_KB=1
# Space-separated queue:megabytes pairs.
MAX_MB="normal:256000 himem:2000000"
# Limit for queues not listed.
DEFAULT_MAX_MB=256000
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

raw=$(parm LSB_SUB_RLIMIT_RSS)
[ -z "$raw" ] && exit 0
case "$raw" in *[!0-9]*) exit 0 ;; esac
queue=$(parm LSB_SUB_QUEUE)
mb=$((raw * LIMIT_UNIT_KB / 1024))
max=$(lookup "$MAX_MB" "$queue" "$DEFAULT_MAX_MB")
if [ "$mb" -gt "$max" ]; then
    reject "Memory limit of ${mb} MB is more than queue '${queue:-default}' can" \
        "provide (${max} MB). The job could never run."
fi
exit 0
