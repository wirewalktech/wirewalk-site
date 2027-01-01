#!/bin/bash
# cap-gpus-per-job.sh - Cap the GPUs one LSF job can request
#
# GPUs are the scarcest resource on most clusters, and one job holding all of
# them blocks every other user for its whole run limit. This esub sets a per-
# job ceiling by queue.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queue:count pairs.
MAX_GPUS="gpu_debug:1 gpu_interactive:1 gpu:8"
# Limit for queues not listed.
DEFAULT_MAX_GPUS=4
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

# Number of GPUs asked for with -gpu "num=N[...]"; "-" or an empty string
# means the site default of one.
gpu_num() {
    case "$1" in
        ""|-) echo 1 ;;
        *num=*) printf '%s' "$1" | sed -n 's/.*num=\([0-9][0-9]*\).*/\1/p' ;;
        *) echo 1 ;;
    esac
}

req=$(parm LSB_SUB4_GPU_REQ)
[ -z "$req" ] && exit 0
num=$(gpu_num "$req")
queue=$(parm LSB_SUB_QUEUE)
limit=$(lookup "$MAX_GPUS" "$queue" "$DEFAULT_MAX_GPUS")
if [ "${num:-1}" -gt "$limit" ]; then
    reject "Job requests $num GPUs; queue '${queue:-default}' allows $limit per job."
fi
exit 0
