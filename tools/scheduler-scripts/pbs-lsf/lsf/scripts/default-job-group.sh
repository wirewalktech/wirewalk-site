#!/bin/bash
# default-job-group.sh - Put every LSF job in a per-user job group
#
# Job groups let you cap running jobs per group and act on many jobs at once,
# but only jobs submitted with -g belong to one. This esub files every job
# under a per-user group automatically.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Parent job group. The job is placed in PREFIX/username.
GROUP_PREFIX="/users"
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
# bmod and brestart also run esubs; their parameter file holds only the
# options being changed, so "option is missing" checks must skip them.
is_bmod() {
    [ "$(parm LSB_SUB_MODIFY)" = "Y" ] || [ "$(parm LSB_SUB_RESTART)" = "Y" ]
}

USER_NAME=$(id -un)

is_bmod && exit 0
[ -n "$(parm LSB_SUB2_JOB_GROUP)" ] && exit 0
modify LSB_SUB2_JOB_GROUP "$GROUP_PREFIX/$USER_NAME"
exit 0
