#!/bin/bash
# set-app-profile-from-command.sh - Pick the LSF application profile from the command name
#
# Application profiles carry the right run limits, pre-exec steps and resource
# requirements for a code, but only if users remember -app. This esub selects
# the profile from the first word of the command.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated command:profile pairs. The command is matched on its base
# name.
COMMAND_PROFILES="fluent:fluent_app abaqus:abaqus_app vasp_std:vasp_app"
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
[ -n "$(parm LSB_SUB3_APP)" ] && exit 0
cmd=$(parm LSB_SUB_COMMAND_LINE)
first=${cmd%% *}
first=${first##*/}
profile=$(lookup "$COMMAND_PROFILES" "$first" "")
[ -n "$profile" ] && modify LSB_SUB3_APP "$profile"
exit 0
