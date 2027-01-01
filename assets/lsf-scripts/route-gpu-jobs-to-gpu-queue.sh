#!/bin/bash
# route-gpu-jobs-to-gpu-queue.sh - Route LSF jobs that request GPUs to the GPU queue
#
# Users forget -q gpu, and a GPU request in a CPU queue pends forever on hosts
# that have no GPUs. This esub puts GPU work in the right queue at submission.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Queue that GPU jobs are routed to.
GPU_QUEUE="gpu"
# Space-separated queues where GPU requests are valid.
GPU_QUEUES="gpu gpu_debug gpu_interactive"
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

gpu=$(parm LSB_SUB4_GPU_REQ)
resreq=$(parm LSB_SUB_RES_REQ)
case "$resreq" in *ngpus*) gpu=${gpu:-rusage} ;; esac
[ -z "$gpu" ] && exit 0
queue=$(parm LSB_SUB_QUEUE)
if [ -z "$queue" ]; then
    is_bmod && exit 0
    modify LSB_SUB_QUEUE "$GPU_QUEUE"
    exit 0
fi
in_list "$GPU_QUEUES" "$queue" && exit 0
reject "This job requests GPUs but queue '$queue' has none. Use -q $GPU_QUEUE."
