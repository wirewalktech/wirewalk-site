#!/bin/bash
# default-run-limit-by-queue.sh - Set a default LSF run limit per queue
#
# A job with no run limit is treated as endless, so nothing can be backfilled
# around it. This esub gives such jobs a modest default per queue and tells
# the user what it chose.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queue:minutes pairs.
DEFAULT_MINUTES="short:30 normal:240 long:1440"
# Default for queues not listed and for jobs without -q.
FALLBACK_MINUTES=60
# Set to 1 to suppress the notice.
QUIET=0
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
# Look up KEY in a "key:value key:value" table, else print the default.
lookup() {
    for kv in $1; do
        if [ "${kv%%:*}" = "$2" ]; then echo "${kv#*:}"; return; fi
    done
    echo "$3"
}

is_bmod && exit 0
[ -n "$(parm LSB_SUB_RLIMIT_RUN)" ] && exit 0
queue=$(parm LSB_SUB_QUEUE)
minutes=$(lookup "$DEFAULT_MINUTES" "$queue" "$FALLBACK_MINUTES")
modify LSB_SUB_RLIMIT_RUN $((minutes * 60))
[ "$QUIET" = 1 ] || echo "No run limit given: using -W $minutes (minutes)." >&2
exit 0
