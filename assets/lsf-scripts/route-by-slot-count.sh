#!/bin/bash
# route-by-slot-count.sh - Route LSF jobs by slot count
#
# Serial jobs scattered over every host fragment the cluster so that large
# parallel jobs cannot find whole hosts. Splitting the two into queues bound
# to different host pools keeps both moving.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Jobs with at most this many slots go to SMALL_QUEUE.
SMALL_MAX_SLOTS=16
# Queue for serial and small jobs.
SMALL_QUEUE="small"
# Queue for larger jobs.
LARGE_QUEUE="parallel"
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

is_bmod && exit 0
[ -n "$(parm LSB_SUB_QUEUE)" ] && exit 0
n=$(parm LSB_SUB_MAX_NUM_PROCESSORS)
[ -z "$n" ] && n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) n=1 ;; esac
if [ "${n:-1}" -le "$SMALL_MAX_SLOTS" ]; then
    modify LSB_SUB_QUEUE "$SMALL_QUEUE"
else
    modify LSB_SUB_QUEUE "$LARGE_QUEUE"
fi
exit 0
