#!/bin/bash
# validate-project-membership.sh - Check LSF projects against a membership file
#
# A format check does not stop a user charging work to another group's
# project. This esub checks membership against a file exported from your
# allocation database.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Text file of 'project: user1 user2 ...' lines, readable by all users.
MEMBERSHIP_FILE="/shared/lsf/site/project_members"
# Accept jobs when the file is unreadable (1) or reject them (0).
FAIL_OPEN=1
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
if [ ! -r "$MEMBERSHIP_FILE" ]; then
    [ "$FAIL_OPEN" = 1 ] && exit 0
    reject "Project membership data is unavailable; try again later."
fi
mine=$(sed 's/#.*//' "$MEMBERSHIP_FILE" | awk -F: -v u="$USER_NAME" '
    NF >= 2 { n = split($2, users, " "); for (i = 1; i <= n; i++) if (users[i] == u) { gsub(/ /, "", $1); print $1 } }' | tr '\n' ' ')
mine=${mine% }
project=$(parm LSB_SUB_PROJECT_NAME)
if [ -n "$project" ] && [ "$project" != "default" ]; then
    in_list "$mine" "$project" && exit 0
    reject "You are not a member of project '$project'. Your projects: ${mine:-none}"
fi
set -- $mine
case $# in
    0) reject "You do not belong to any project; contact the administrators." ;;
    1) modify LSB_SUB_PROJECT_NAME "$1" ;;
    *) reject "You belong to several projects ($mine). Choose one with bsub -P." ;;
esac
exit 0
