#!/bin/bash
# default-project-from-group.sh - Set the LSF project from the user's Unix group
#
# Jobs submitted without -P are recorded under the project named default and
# drop out of per-project reports. This esub assigns a project from the user's
# primary group.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated unixgroup:project pairs.
GROUP_PROJECTS="chem:proj123 physics:proj456"
# For groups not in the table, use the group name as the project.
USE_GROUP_NAME=1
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
# Look up KEY in a "key:value key:value" table, else print the default.
lookup() {
    for kv in $1; do
        if [ "${kv%%:*}" = "$2" ]; then echo "${kv#*:}"; return; fi
    done
    echo "$3"
}

is_bmod && exit 0
current=$(parm LSB_SUB_PROJECT_NAME)
if [ -n "$current" ] && [ "$current" != "default" ]; then
    exit 0
fi
group=$(id -gn)
project=$(lookup "$GROUP_PROJECTS" "$group" "")
if [ -z "$project" ] && [ "$USE_GROUP_NAME" = 1 ]; then
    project=$group
fi
[ -n "$project" ] && modify LSB_SUB_PROJECT_NAME "$project"
exit 0
