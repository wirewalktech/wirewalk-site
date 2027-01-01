#!/bin/bash
# force-gpu-exclusive-mode.sh - Make LSF GPU jobs exclusive by default
#
# In shared mode LSF may place several jobs on one GPU, and the second job
# then fails with out-of-memory or halves the first one's speed. This esub
# makes exclusive use the default while still honoring an explicit choice.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues where GPU sharing stays the default.
SHARED_QUEUES="gpu_shared"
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
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

req=$(parm LSB_SUB4_GPU_REQ)
[ -z "$req" ] && exit 0
in_list "$SHARED_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
case "$req" in
    *j_exclusive=*|*mode=exclusive_process*) exit 0 ;;
    -) modify LSB_SUB4_GPU_REQ "num=1:j_exclusive=yes" ;;
    *) modify LSB_SUB4_GPU_REQ "$req:j_exclusive=yes" ;;
esac
exit 0
