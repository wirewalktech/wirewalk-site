#!/bin/bash
# block-mail-on-large-arrays.sh - Refuse per-job mail on large LSF job arrays
#
# With -B or -N every element of a job array sends its own mail. On a large
# array that floods the mail relay and can get the cluster's sender address
# blocklisted.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Largest array that may request -B or -N.
MAX_ELEMENTS_WITH_MAIL=20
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

# Print "start end sSTEP" for a job name such as name[1-100:2]%10 (the step
# keeps an "s" prefix so an absent step is still a word). Prints nothing
# when the name has no array index list.
array_spec() {
    printf '%s' "$1" | sed -n 's/^[^[]*\[\([0-9][0-9]*\)-\([0-9][0-9]*\)\(:\([0-9][0-9]*\)\)\{0,1\}[^]]*\]\(%[0-9][0-9]*\)\{0,1\}$/\1 \2 s\4/p'
}

spec=$(array_spec "$(parm LSB_SUB_JOB_NAME)")
[ -z "$spec" ] && exit 0
if [ "$(parm LSB_SUB_NOTIFY_BEGIN)" != "Y" ] && [ "$(parm LSB_SUB_NOTIFY_END)" != "Y" ]; then
    exit 0
fi
# shellcheck disable=SC2086
set -- $spec
step=${3#s}
[ "${step:-0}" -lt 1 ] && step=1
count=$(( ($2 - $1) / step + 1 ))
if [ "$count" -gt "$MAX_ELEMENTS_WITH_MAIL" ]; then
    reject "A $count element array with -B or -N would send at least $count emails." \
        "Remove -B and -N and check results with bjobs."
fi
exit 0
