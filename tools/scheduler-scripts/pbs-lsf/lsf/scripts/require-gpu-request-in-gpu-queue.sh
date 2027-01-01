#!/bin/bash
# require-gpu-request-in-gpu-queue.sh - Keep CPU-only jobs out of the LSF GPU queue
#
# GPU hosts have many cores, so CPU-only jobs in the GPU queue run happily and
# leave the GPUs idle but unreachable. This esub requires a GPU request in the
# GPU queues.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues that serve GPU hosts.
GPU_QUEUES="gpu gpu_debug"
# Set to 1 if the queues define GPU_REQ, so a job without -gpu still gets a
# GPU.
QUEUE_HAS_DEFAULT_GPU_REQ=0
# Space-separated users allowed to run CPU-only jobs there.
EXEMPT_USERS="lsfadmin"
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

USER_NAME=$(id -un)

is_bmod && exit 0
queue=$(parm LSB_SUB_QUEUE)
in_list "$GPU_QUEUES" "$queue" || exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
[ "$QUEUE_HAS_DEFAULT_GPU_REQ" = 1 ] && exit 0
[ -n "$(parm LSB_SUB4_GPU_REQ)" ] && exit 0
case "$(parm LSB_SUB_RES_REQ)" in *ngpus*) exit 0 ;; esac
reject "Queue '$queue' is for GPU jobs. Request GPUs, for example:" \
    "bsub -q $queue -gpu \"num=1\" ..."
