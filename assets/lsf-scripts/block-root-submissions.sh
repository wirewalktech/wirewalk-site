#!/bin/bash
# block-root-submissions.sh - Block root and system accounts from submitting LSF jobs
#
# Jobs submitted as root or a service account run with that identity on the
# execution hosts and leave files ordinary cleanup cannot touch. This esub
# refuses them unless the account is explicitly allowed.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Lowest UID allowed to submit.
MIN_UID=1000
# Space-separated accounts that may never submit.
DENY_USERS="root nobody"
# Space-separated accounts allowed despite a low UID.
ALLOW_USERS="lsfadmin"
# ------------------------------------------------------------ END CONFIG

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

uid=$(id -u)
in_list "$ALLOW_USERS" "$USER_NAME" && exit 0
if in_list "$DENY_USERS" "$USER_NAME"; then
    reject "User '$USER_NAME' is not allowed to submit jobs."
fi
if [ "$uid" -lt "$MIN_UID" ]; then
    reject "Account '$USER_NAME' (uid $uid) is a system account and cannot submit jobs."
fi
exit 0
