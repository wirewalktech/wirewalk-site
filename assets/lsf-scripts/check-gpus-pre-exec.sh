#!/bin/bash
# check-gpus-pre-exec.sh - Check GPU health in an LSF pre-exec
#
# A GPU that has fallen off the bus makes every job sent to that host fail in
# its first seconds, and LSF keeps sending more. This pre-exec tests the GPUs
# first and sends the job back to the queue when they are not usable.
#
# Kind: LSF pre-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# nvidia-smi command.
NVIDIA_SMI="nvidia-smi"
# GPUs that must answer on the host.
MIN_GPUS=1
# Seconds to wait for nvidia-smi.
TIMEOUT=30
# Directory where a failure marker is left. Must exist and be mode 1777.
MARKER_DIR="/var/tmp/lsf_health"
# ------------------------------------------------------------ END CONFIG

fail() {
    [ -d "$MARKER_DIR" ] && echo "$(date +%s) job ${LSB_JOBID:-?}: $1" > "$MARKER_DIR/gpu_check_failed" 2>/dev/null
    echo "pre-exec on $(hostname): $1" >&2
    exit 1
}
out=$(timeout "$TIMEOUT" "$NVIDIA_SMI" \
    --query-gpu=index,ecc.errors.uncorrected.volatile.total \
    --format=csv,noheader,nounits 2>/dev/null) || fail "nvidia-smi failed"
count=$(printf '%s\n' "$out" | grep -c '^[0-9]')
[ "$count" -ge "$MIN_GPUS" ] || fail "$count GPU(s) answer, $MIN_GPUS expected"
bad=$(printf '%s\n' "$out" | awk -F', *' '$2 ~ /^[0-9]+$/ && $2 > 0 { print $1 }' | tr '\n' ' ')
[ -z "$bad" ] || fail "uncorrected ECC errors on GPU(s) $bad"
exit 0
