#!/bin/bash
# block-user-pre-exec.sh - Block job-level pre-exec and post-exec commands in LSF
#
# A user pre-exec command that exits non-zero sends the job back to the queue
# to be tried on the next host, and the next, so one bad script churns through
# the cluster. Most sites have no need for job-level pre-exec.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues where bsub -E and -Ep are allowed.
ALLOWED_QUEUES=""
# Set to 0 to allow job-level post-exec (-Ep) everywhere.
BLOCK_POST_EXEC=1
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
in_list "$ALLOWED_QUEUES" "$queue" && exit 0
if [ -n "$(parm LSB_SUB_PRE_EXEC)" ]; then
    reject "Job-level pre-exec commands (bsub -E) are not allowed. Put setup" \
        "steps at the top of the job script."
fi
if [ "$BLOCK_POST_EXEC" = 1 ] && [ -n "$(parm LSB_SUB3_POST_EXEC)" ]; then
    reject "Job-level post-exec commands (bsub -Ep) are not allowed."
fi
exit 0
