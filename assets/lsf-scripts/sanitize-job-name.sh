#!/bin/bash
# sanitize-job-name.sh - Enforce a naming pattern for LSF jobs
#
# Job names end up in output file names, in dependency expressions and in
# monitoring dashboards. Names with spaces, quotes or shell metacharacters
# break scripts that parse them.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Longest job name accepted, not counting the array index list.
MAX_LENGTH=64
# Extended regular expression a job name must match.
NAME_PATTERN="^[A-Za-z0-9][A-Za-z0-9_.+=-]*$"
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

name=$(parm LSB_SUB_JOB_NAME)
[ -z "$name" ] && exit 0
base=${name%%\[*}
if [ "${#base}" -gt "$MAX_LENGTH" ]; then
    reject "Job name is ${#base} characters; the limit is $MAX_LENGTH."
fi
if [ -n "$base" ] && ! printf '%s' "$base" | grep -Eq "$NAME_PATTERN"; then
    reject "Job name '$base' has characters that are not allowed." \
        "Use letters, digits and _ . + = -"
fi
exit 0
