#!/bin/bash
# flexlm-license-elim.sh - Report free FlexLM license seats to LSF with an elim
#
# Jobs that reserve a license resource only wait correctly if LSF knows how
# many seats are free. This elim asks the license server on a schedule and
# reports the free seats per feature as shared resources.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated resource:feature pairs. The resource names must be defined
# in lsf.shared.
FEATURES="lic_fluent:fluent lic_abaqus:abaqus"
# Path to lmutil.
LMUTIL="/opt/flexlm/bin/lmutil"
# port@host of the license server.
LICENSE_SERVER="27000@licserver"
# Seconds between reports (not less than 15).
INTERVAL=60
# ------------------------------------------------------------ END CONFIG

# Shared license counts are reported once for the cluster, from the
# management host.
if [ "${LSF_MASTER:-Y}" != "Y" ]; then
    exit "${ELIM_ABORT_VALUE:-97}"
fi
while :; do
    report=""
    count=0
    for pair in $FEATURES; do
        resource=${pair%%:*}
        feature=${pair#*:}
        free=$("$LMUTIL" lmstat -c "$LICENSE_SERVER" -f "$feature" 2>/dev/null |
            sed -n "s/^Users of $feature: *(Total of \\([0-9]*\\) licenses\\{0,1\\} issued; *Total of \\([0-9]*\\) licenses\\{0,1\\} in use).*/\\1 \\2/p" |
            awk 'NR == 1 { f = $1 - $2; if (f < 0) f = 0; print f }')
        report="$report $resource ${free:-0}"
        count=$((count + 1))
    done
    report="$count$report"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
