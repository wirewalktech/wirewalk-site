#!/bin/bash
# log-submissions-as-json.sh - Log every LSF submission, accepted or failed, to syslog
#
# lsb.events records jobs that were accepted, in a format that needs a parser,
# and nothing about submissions that failed. An epsub runs after every
# submission attempt and knows the outcome, so it can log both.
#
# Kind: LSF epsub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# syslog tag.
TAG="lsf-submit"
# syslog facility.priority.
FACILITY="local3.info"
# logger command (a full path if it is not on PATH).
LOGGER="logger"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}

# Escape a string for use inside a JSON string literal.
json_escape() {
    printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' | tr -d '\n\r\t'
}

job_id=${LSB_SUB_JOB_ID:--1}
record=$(printf '{"user":"%s","host":"%s","job_id":%s,"queue":"%s","err":%s,"project":"%s","slots":"%s","run_limit_s":"%s","name":"%s"}' \
    "$(json_escape "$(id -un)")" "$(json_escape "$(hostname)")" \
    "${job_id:--1}" "$(json_escape "${LSB_SUB_JOB_QUEUE:-}")" "${LSB_SUB_JOB_ERR:-0}" \
    "$(json_escape "$(parm LSB_SUB_PROJECT_NAME)")" \
    "$(json_escape "$(parm LSB_SUB_NUM_PROCESSORS)")" \
    "$(json_escape "$(parm LSB_SUB_RLIMIT_RUN)")" \
    "$(json_escape "$(parm LSB_SUB_JOB_NAME)")")
"$LOGGER" -t "$TAG" -p "$FACILITY" -- "$record" 2>/dev/null
exit 0
