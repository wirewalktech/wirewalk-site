#!/bin/bash
# limit-core-and-umask-starter.sh - LSF job starter that sets umask and resource limits
#
# Jobs inherit limits and umask from the daemon that starts them, not from the
# user's login shell, so output files come out with surprising permissions and
# codes fail on a low stack or file limit. This starter sets them explicitly
# for every job in the queue.
#
# Kind: LSF job starter
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# umask for job processes.
UMASK="027"
# ulimit -c value; empty leaves it unchanged.
CORE_LIMIT="0"
# ulimit -n value; empty leaves it unchanged.
NOFILE_LIMIT="65536"
# ulimit -s value; empty leaves it unchanged.
STACK_LIMIT="unlimited"
# ------------------------------------------------------------ END CONFIG

umask "$UMASK"
set_limit() {
    [ -n "$2" ] || return 0
    ulimit "$1" "$2" 2>/dev/null || echo "job starter: cannot set ulimit $1 $2 on $(hostname)" >&2
}
set_limit -c "$CORE_LIMIT"
set_limit -n "$NOFILE_LIMIT"
set_limit -s "$STACK_LIMIT"
if [ $# -eq 1 ]; then
    exec /bin/sh -c "$1"
fi
exec "$@"
