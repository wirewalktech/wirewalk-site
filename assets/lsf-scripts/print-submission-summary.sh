#!/bin/bash
# print-submission-summary.sh - Tell LSF users where their job actually went
#
# When esubs route jobs and fill in defaults, what is queued is not what the
# user typed. A one-line summary after submission shows the final queue and
# limits, which saves a round of bjobs -l and support tickets.
#
# Kind: LSF epsub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Users can set this environment variable to 1 to suppress the summary.
QUIET_VAR="SITE_SUBMIT_QUIET"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}

job_id=${LSB_SUB_JOB_ID:--1}
[ "$job_id" = "-1" ] && exit 0
eval "quiet=\${$QUIET_VAR:-0}"
# shellcheck disable=SC2154
[ "$quiet" = 1 ] && exit 0
asked=$(parm LSB_SUB_QUEUE)
final=${LSB_SUB_JOB_QUEUE:-$asked}
slots=$(parm LSB_SUB_NUM_PROCESSORS)
limit=$(parm LSB_SUB_RLIMIT_RUN)
line="Job $job_id: queue ${final:-default}, ${slots:-1} slot(s)"
case "$limit" in
    ''|*[!0-9]*) line="$line, no run limit" ;;
    *) line="$line, run limit $((limit / 60)) min" ;;
esac
if [ -n "$asked" ] && [ -n "$final" ] && [ "$asked" != "$final" ]; then
    line="$line (queue changed from $asked by site policy)"
fi
echo "$line" >&2
exit 0
