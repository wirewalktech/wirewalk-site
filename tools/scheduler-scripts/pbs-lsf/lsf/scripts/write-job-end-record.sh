#!/bin/bash
# write-job-end-record.sh - Write a JSON record when each LSF job ends
#
# lsb.acct holds everything about finished jobs in a positional format that
# needs a dedicated parser. A JSON line written as each job ends gives log
# platforms the basics with no parser at all.
#
# Kind: LSF post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# syslog tag.
TAG="lsf-job-end"
# syslog facility.priority.
FACILITY="local3.info"
# logger command.
LOGGER="logger"
# ------------------------------------------------------------ END CONFIG

# Escape a string for use inside a JSON string literal.
json_escape() {
    printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' | tr -d '\n\r\t'
}

record=$(printf '{"job_id":%s,"index":%s,"user":"%s","queue":"%s","project":"%s","slots":%s,"hosts":"%s","exit_stat":%s,"requeued":%s,"host":"%s"}' \
    "${LSB_JOBID:-0}" "${LSB_JOBINDEX:-0}" "$(json_escape "$(id -un)")" \
    "$(json_escape "${LSB_QUEUE:-}")" "$(json_escape "${LSB_PROJECT_NAME:-}")" \
    "${LSB_DJOB_NUMPROC:-1}" "$(json_escape "${LSB_MCPU_HOSTS:-}")" \
    "${LSB_JOBEXIT_STAT:-0}" "$([ -n "${LSB_JOBPEND:-}" ] && echo true || echo false)" \
    "$(json_escape "$(hostname)")")
"$LOGGER" -t "$TAG" -p "$FACILITY" -- "$record" 2>/dev/null
exit 0
