#!/bin/bash
# cpu-temperature-elim.sh - Report CPU temperature to LSF with an elim
#
# A failed fan or a blocked air path shows as one host running far hotter than
# its neighbours before it throttles or shuts down. Publishing CPU temperature
# as a load index makes such hosts stand out in lsload.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="cpu_temp"
# sysfs temperature files in millidegrees Celsius.
TEMP_GLOB="/sys/class/hwmon/hwmon*/temp*_input"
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

hottest() {
    # shellcheck disable=SC2086
    cat $TEMP_GLOB 2>/dev/null | awk '$1 ~ /^[0-9]+$/ { if ($1 > m) m = $1; n++ }
                                      END { if (!n) exit 1; printf "%d", m / 1000 }'
}
hottest > /dev/null || exit "${ELIM_ABORT_VALUE:-97}"
while :; do
    temp=$(hottest) || temp=0
    report="1 $RESOURCES $temp"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
