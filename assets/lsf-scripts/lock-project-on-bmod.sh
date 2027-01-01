#!/bin/bash
# lock-project-on-bmod.sh - Lock the LSF project and user group after submission
#
# Checking the project at submission means little if bmod -P can swap it
# afterwards. This esub freezes the charging options for everyone except the
# administrators you list.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated users allowed to change project and user group.
ADMINS="lsfadmin"
# Also lock bmod -G.
LOCK_USER_GROUP=1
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

[ "$(parm LSB_SUB_MODIFY)" = "Y" ] || exit 0
in_list "$ADMINS" "$USER_NAME" && exit 0
if [ -n "$(parm LSB_SUB_PROJECT_NAME)" ]; then
    reject "The project of a submitted job cannot be changed. Kill and resubmit the job."
fi
if [ "$LOCK_USER_GROUP" = 1 ] && [ -n "$(parm LSB_SUB_USER_GROUP)" ]; then
    reject "The user group of a submitted job cannot be changed. Kill and resubmit the job."
fi
exit 0
