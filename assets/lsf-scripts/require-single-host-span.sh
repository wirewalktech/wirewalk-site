#!/bin/bash
# require-single-host-span.sh - Keep LSF jobs in the SMP queue on one host
#
# A threaded program submitted with -n 16 and no span can be given slots on
# several hosts, where it runs 16 threads on the first host's 4 slots. This
# esub pins multi-slot jobs in SMP queues to one host.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues for shared-memory jobs.
SMP_QUEUES="smp threaded"
# Slots on the largest host; bigger single-host requests are rejected.
MAX_HOST_SLOTS=128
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
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

queue=$(parm LSB_SUB_QUEUE)
in_list "$SMP_QUEUES" "$queue" || exit 0
n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) exit 0 ;; esac
[ "${n:-1}" -le 1 ] && exit 0
if [ "$n" -gt "$MAX_HOST_SLOTS" ]; then
    reject "Queue '$queue' runs each job on one host; -n $n is more than the" \
        "largest host has ($MAX_HOST_SLOTS)."
fi
resreq=$(parm LSB_SUB_RES_REQ)
case "$resreq" in
    *span\[*) exit 0 ;;
esac
modify LSB_SUB_RES_REQ "${resreq:+$resreq }span[hosts=1]"
exit 0
