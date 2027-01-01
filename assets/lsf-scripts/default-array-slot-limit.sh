#!/bin/bash
# default-array-slot-limit.sh - Give LSF job arrays a default concurrency limit
#
# An array of thousands of elements with no slot limit starts on every free
# slot the moment it becomes eligible. This esub adds a default limit that
# users can still set lower or, up to a ceiling, higher.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Concurrent elements when the user gives no %limit.
DEFAULT_LIMIT=100
# Highest %limit a user may ask for.
MAX_LIMIT=500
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

# Print "start end sSTEP" for a job name such as name[1-100:2]%10 (the step
# keeps an "s" prefix so an absent step is still a word). Prints nothing
# when the name has no array index list.
array_spec() {
    printf '%s' "$1" | sed -n 's/^[^[]*\[\([0-9][0-9]*\)-\([0-9][0-9]*\)\(:\([0-9][0-9]*\)\)\{0,1\}[^]]*\]\(%[0-9][0-9]*\)\{0,1\}$/\1 \2 s\4/p'
}

is_bmod && exit 0
name=$(parm LSB_SUB_JOB_NAME)
spec=$(array_spec "$name")
[ -z "$spec" ] && exit 0
limit=$(printf '%s' "$name" | sed -n 's/.*\]%\([0-9][0-9]*\)$/\1/p')
if [ -z "$limit" ]; then
    # shellcheck disable=SC2086
    set -- $spec
    step=${3#s}
    [ "${step:-0}" -lt 1 ] && step=1
    count=$(( ($2 - $1) / step + 1 ))
    [ "$count" -le "$DEFAULT_LIMIT" ] && exit 0
    modify LSB_SUB_JOB_NAME "${name}%${DEFAULT_LIMIT}"
elif [ "$limit" -gt "$MAX_LIMIT" ]; then
    modify LSB_SUB_JOB_NAME "${name%\%*}%${MAX_LIMIT}"
fi
exit 0
