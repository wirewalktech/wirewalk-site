#!/bin/bash
# module-environment-starter.sh - LSF job starter that gives jobs a clean module environment
#
# LSF copies the submission environment into the job, including whatever
# modules the user had loaded at the time. Jobs then depend on the state of a
# login shell nobody remembers. This starter gives every job the same known
# starting point.
#
# Kind: LSF job starter
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Script that defines the module command.
MODULES_INIT="/etc/profile.d/modules.sh"
# Space-separated modules to load for every job.
DEFAULT_MODULES=""
# Set to 0 to keep modules inherited from the submission environment.
PURGE=1
# ------------------------------------------------------------ END CONFIG

if [ -r "$MODULES_INIT" ]; then
    # shellcheck disable=SC1090
    . "$MODULES_INIT"
    if command -v module > /dev/null 2>&1; then
        [ "$PURGE" = 1 ] && module purge > /dev/null 2>&1
        for m in $DEFAULT_MODULES; do
            module load "$m" > /dev/null 2>&1 || echo "job starter: cannot load module $m" >&2
        done
    fi
fi
# LSF passes the user's command either as separate words or, when the starter
# is configured with "%USRCMD", as one string.
if [ $# -eq 1 ]; then
    exec /bin/sh -c "$1"
fi
exec "$@"
