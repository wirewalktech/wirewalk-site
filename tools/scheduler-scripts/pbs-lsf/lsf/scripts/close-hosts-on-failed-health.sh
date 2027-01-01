#!/bin/bash
# close-hosts-on-failed-health.sh - Close LSF hosts that fail a health check and reopen them
#
# Most sites have a host health script; the missing piece is the link to LSF.
# This tool runs the script, closes the host with the failure reason as the
# comment, and reopens only hosts that it closed itself.
#
# Kind: LSF admin utility
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Executable that exits 0 when the host is healthy and prints a reason
# otherwise.
HEALTH_SCRIPT="/opt/site/bin/node_health"
# Directory where pre-exec checks leave failure markers.
MARKER_DIR="/var/tmp/lsf_health"
# Remembers that this tool closed the host.
STATE_FILE="/var/run/lsf_health_closed"
# badmin command (source the LSF profile in the cron entry, or give a full
# path).
BADMIN="badmin"
# Seconds before the health script counts as hung.
TIMEOUT=60
# ------------------------------------------------------------ END CONFIG

host=$(hostname)
reason=""
if [ -x "$HEALTH_SCRIPT" ]; then
    out=$(timeout "$TIMEOUT" "$HEALTH_SCRIPT" 2>&1)
    rc=$?
    if [ "$rc" -ne 0 ]; then
        reason=$(printf '%s\n' "$out" | head -n 1)
        reason=${reason:-health script exit $rc}
    fi
fi
if [ -z "$reason" ] && [ -d "$MARKER_DIR" ]; then
    for marker in "$MARKER_DIR"/*_failed; do
        [ -e "$marker" ] || continue
        reason="pre-exec check: $(head -n 1 "$marker" | cut -d' ' -f2-)"
        break
    done
fi
if [ -n "$reason" ]; then
    if [ ! -e "$STATE_FILE" ]; then
        "$BADMIN" hclose -C "health: $reason" "$host" && echo "$reason" > "$STATE_FILE"
    fi
    exit 1
fi
if [ -e "$STATE_FILE" ]; then
    "$BADMIN" hopen -C "health: recovered" "$host" && rm -f -- "$STATE_FILE"
fi
exit 0
