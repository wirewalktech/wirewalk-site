#!/bin/bash
# apptainer-job-starter.sh - LSF job starter that runs jobs inside an Apptainer image
#
# Users want to run their command in a container without wrapping every job
# script in the runtime's syntax. With this starter on a queue, setting one
# environment variable at submission is enough.
#
# Kind: LSF job starter
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Environment variable that names the image.
IMAGE_VAR="CONTAINER_IMAGE"
# Runtime command: apptainer or singularity.
APPTAINER="apptainer"
# Comma-separated paths to bind into the container.
BIND_PATHS="/home,/scratch,/project"
# Flag added when the job has GPUs assigned.
GPU_FLAG="--nv"
# ------------------------------------------------------------ END CONFIG

eval "image=\${$IMAGE_VAR:-}"
run_native() {
    if [ $# -eq 1 ]; then
        exec /bin/sh -c "$1"
    fi
    exec "$@"
}
# shellcheck disable=SC2154
[ -n "$image" ] || run_native "$@"
case "$image" in
    /*) if [ ! -r "$image" ]; then
            echo "job starter: container image $image is not readable on $(hostname)" >&2
            exit 1
        fi ;;
esac
flags="--bind $BIND_PATHS"
[ -n "${CUDA_VISIBLE_DEVICES:-}" ] && flags="$flags $GPU_FLAG"
# shellcheck disable=SC2086
if [ $# -eq 1 ]; then
    exec "$APPTAINER" exec $flags "$image" /bin/sh -c "$1"
fi
# shellcheck disable=SC2086
exec "$APPTAINER" exec $flags "$image" "$@"
