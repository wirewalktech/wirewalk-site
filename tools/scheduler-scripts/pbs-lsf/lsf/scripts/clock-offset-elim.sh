#!/bin/bash
# clock-offset-elim.sh - Report each host's clock offset to LSF with an elim
#
# Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes
# build tools rebuild everything. With the offset as a load index, drifting
# hosts are visible in lsload and can be excluded by a select.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="clock_off_ms"
# chronyc command.
CHRONYC="chronyc"
# Value reported when the offset cannot be read.
UNKNOWN_MS=99999
# Seconds between reports (not less than 15).
INTERVAL=300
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
    offset=$("$CHRONYC" tracking 2>/dev/null |
        awk '/^System time/ { printf "%d", $4 * 1000; found = 1 } END { if (!found) exit 1 }') ||
        offset=$UNKNOWN_MS
    report="1 $RESOURCES ${offset:-$UNKNOWN_MS}"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
