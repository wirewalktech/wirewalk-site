#!/bin/bash
# require-rerunnable-in-preemptable-queue.sh - Require rerunnable jobs in a preemptable LSF queue
#
# A low-priority queue that gives way by requeueing jobs only works if its
# jobs can restart from the beginning. This esub makes jobs in such queues
# rerunnable and refuses interactive jobs there.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues whose jobs may be preempted and requeued.
PREEMPTABLE_QUEUES="scavenger idle"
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

queue=$(parm LSB_SUB_QUEUE)
in_list "$PREEMPTABLE_QUEUES" "$queue" || exit 0
is_bmod && exit 0
if [ "$(parm LSB_SUB_INTERACTIVE)" = "Y" ]; then
    reject "Queue '$queue' is preemptable; interactive jobs cannot be rerun there."
fi
case "$(parm LSB_SUB_RERUNNABLE)" in
    N) reject "Queue '$queue' is preemptable: jobs must be rerunnable (remove -rn)." ;;
    Y) exit 0 ;;
esac
modify LSB_SUB_RERUNNABLE Y
exit 0
