#!/bin/bash
# scratch-free-space-elim.sh - Report free local scratch space to LSF with an elim
#
# The built-in tmp index covers /tmp only. Sites with a separate local scratch
# filesystem need their own index so that jobs can ask for hosts with space,
# and hosts full of leftovers stop receiving work.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="scratch_free"
# Filesystem to measure.
SCRATCH_PATH="/scratch/local"
# Seconds between reports (not less than 15).
INTERVAL=60
# ------------------------------------------------------------ END CONFIG

# LIM sets LSF_RESOURCES to the external resources it expects from this host.
# If none of ours is listed, exit with ELIM_ABORT_VALUE so MELIM does not
# restart this elim here.
if [ -n "${LSF_RESOURCES:-}" ]; then
    wanted=0
    for name in $RESOURCES; do
        case " $LSF_RESOURCES " in *" $name "*) wanted=1 ;; esac
    done
    [ "$wanted" = 1 ] || exit "${ELIM_ABORT_VALUE:-97}"
fi

while :; do
    free_mb=$(df -Pm "$SCRATCH_PATH" 2>/dev/null | awk 'NR == 2 { print $4 }')
    case "$free_mb" in ''|*[!0-9]*) free_mb=0 ;; esac
    report="1 $RESOURCES $free_mb"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
