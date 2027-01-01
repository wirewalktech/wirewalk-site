#!/bin/bash
# submission-freeze-switch.sh - Freeze LSF job submission with a flag file
#
# During a filesystem outage or an upgrade you want to stop new jobs arriving
# without shutting down mbatchd or closing every queue. Creating one file
# turns submissions off, and its first line tells users why.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Submissions are refused while this file exists. It must be visible on every
# submission host.
FLAG_FILE="/shared/lsf/site/NOSUBMIT"
# Message used when the flag file is empty.
DEFAULT_MESSAGE="Job submission is temporarily disabled for maintenance."
# Space-separated users who can still submit.
EXEMPT_USERS="lsfadmin"
# Space-separated queues that stay open.
EXEMPT_QUEUES="admin"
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

[ -e "$FLAG_FILE" ] || exit 0
is_bmod && exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
message=$(head -n 1 "$FLAG_FILE" 2>/dev/null)
reject "${message:-$DEFAULT_MESSAGE}"
