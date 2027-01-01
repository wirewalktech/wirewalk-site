#!/bin/bash
# cap-user-priority.sh - Cap the priority users can give their own LSF jobs
#
# With user-assigned job priority enabled, everyone soon submits at the
# maximum and the feature stops meaning anything. This esub keeps ordinary
# users below a ceiling so that higher values stay available for real urgency.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Highest -sp value an ordinary user may set.
MAX_USER_PRIORITY=50
# Set to 1 to reject instead of clamping.
REJECT=0
# Space-separated users who may set any priority.
ADMINS="lsfadmin"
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

USER_NAME=$(id -un)

prio=$(parm LSB_SUB2_JOB_PRIORITY)
[ -z "$prio" ] && exit 0
case "$prio" in *[!0-9]*) exit 0 ;; esac
in_list "$ADMINS" "$USER_NAME" && exit 0
[ "$prio" -le "$MAX_USER_PRIORITY" ] && exit 0
if [ "$REJECT" = 1 ]; then
    reject "Priorities above $MAX_USER_PRIORITY are reserved for administrators."
fi
modify LSB_SUB2_JOB_PRIORITY "$MAX_USER_PRIORITY"
echo "Priority lowered to $MAX_USER_PRIORITY (site maximum for users)." >&2
exit 0
