#!/bin/bash
# low-priority-nice-starter.sh - LSF job starter that runs scavenger jobs at low priority
#
# Jobs in an opportunistic queue should not slow down the paying work they
# share a host with. Running them niced and in the idle I/O class lets them
# use spare cycles and disk time without competing.
#
# Kind: LSF job starter
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# nice value for the job.
NICE_LEVEL=19
# ionice class: 3 is idle, 2 is best effort. Empty disables ionice.
IONICE_CLASS=3
# ------------------------------------------------------------ END CONFIG

prefix=""
if command -v nice > /dev/null 2>&1; then
    prefix="nice -n $NICE_LEVEL"
fi
if [ -n "$IONICE_CLASS" ] && command -v ionice > /dev/null 2>&1; then
    prefix="$prefix ionice -c $IONICE_CLASS"
fi
# shellcheck disable=SC2086
if [ $# -eq 1 ]; then
    exec $prefix /bin/sh -c "$1"
fi
# shellcheck disable=SC2086
exec $prefix "$@"
