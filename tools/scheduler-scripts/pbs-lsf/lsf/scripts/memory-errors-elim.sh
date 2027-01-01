#!/bin/bash
# memory-errors-elim.sh - Report memory error counts to LSF with an elim
#
# A failing DIMM first shows as a rising count of corrected errors and then as
# uncorrected ones that crash jobs or corrupt results. Publishing the EDAC
# counters lets queues avoid such hosts and lets you alert on the trend.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Names of the two resources, in this order, as defined in lsf.shared.
RESOURCES="mem_ue mem_ce"
# Directory holding the mc* memory controller directories.
EDAC_DIR="/sys/devices/system/edac/mc"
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

ls "$EDAC_DIR"/mc*/ue_count > /dev/null 2>&1 || exit "${ELIM_ABORT_VALUE:-97}"
# shellcheck disable=SC2086
set -- $RESOURCES
ue_name=$1
ce_name=$2
total() {
    cat "$EDAC_DIR"/mc*/"$1" 2>/dev/null | awk '{ s += $1 } END { printf "%d", s }'
}
while :; do
    report="2 $ue_name $(total ue_count) $ce_name $(total ce_count)"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
