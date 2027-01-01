#!/bin/bash
# require-memory-request.sh - Require a memory request on every LSF job
#
# A job that reserves no memory can be dispatched to a host that is already
# full, and the host then swaps or the OOM killer picks a victim. This esub
# makes users state how much memory the job needs.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Set to 1 to accept jobs that give only -M without rusage[mem=].
ACCEPT_LIMIT_ONLY=0
# Space-separated queues that do not need a memory request.
EXEMPT_QUEUES=""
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

is_bmod && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
resreq=$(parm LSB_SUB_RES_REQ)
if printf '%s' "$resreq" | grep -Eq 'rusage\[([^]]*[^a-z_])?mem *='; then
    exit 0
fi
if [ "$ACCEPT_LIMIT_ONLY" = 1 ] && [ -n "$(parm LSB_SUB_RLIMIT_RSS)" ]; then
    exit 0
fi
reject "No memory requested. Reserve it, for example:" \
    "bsub -R \"rusage[mem=4GB]\" -M 4GB ..."
