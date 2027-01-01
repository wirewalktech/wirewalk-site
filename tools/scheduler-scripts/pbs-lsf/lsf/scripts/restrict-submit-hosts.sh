#!/bin/bash
# restrict-submit-hosts.sh - Allow LSF job submission only from login hosts
#
# Jobs that call bsub from inside a job can multiply without anyone noticing
# until the queue is full. This esub accepts submissions only from hosts whose
# names you list as patterns.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated extended regular expressions matched against the short host
# name.
ALLOWED_HOSTS="^login[0-9]+$ ^lsfmgmt"
# Space-separated users who may submit from anywhere.
EXEMPT_USERS="lsfadmin"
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

in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
host=$(hostname -s 2>/dev/null || hostname)
for pattern in $ALLOWED_HOSTS; do
    if printf '%s' "$host" | grep -Eq "$pattern"; then
        exit 0
    fi
done
reject "Job submission from host '$host' is not allowed. Submit from a login host."
