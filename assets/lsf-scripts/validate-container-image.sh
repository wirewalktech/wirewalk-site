#!/bin/bash
# validate-container-image.sh - Restrict LSF container jobs to approved image locations
#
# Container jobs that pull arbitrary images from the internet or pass options
# such as --privileged bypass the controls on the rest of your software stack.
# This esub accepts only images from places you list.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Environment variable that names the image.
IMAGE_VAR="CONTAINER_IMAGE"
# Environment variable with extra runtime options.
OPTIONS_VAR="CONTAINER_OPTS"
# Space-separated registry prefixes.
ALLOWED_REGISTRIES="registry.example.org/ docker://registry.example.org/"
# Space-separated directory prefixes for image files.
ALLOWED_PATHS="/apps/containers/ /project/"
# Space-separated runtime options users may not pass.
BLOCKED_OPTIONS="--privileged --cap-add --device --pid=host --net=host --fakeroot"
# ------------------------------------------------------------ END CONFIG

# Reject the job. An esub that aborts must not write to the modify files.
reject() {
    echo "$*" >&2
    exit "${LSB_SUB_ABORT_VALUE:-97}"
}
# Change one bsub option for this job.
modify() {
    if printf '%s' "$2" | grep -Eq '^(Y|N|SUB_RESET|[0-9]+)$'; then
        echo "$1=$2" >> "$LSB_SUB_MODIFY_FILE"
    else
        echo "$1=\"$2\"" >> "$LSB_SUB_MODIFY_FILE"
    fi
}

eval "image=\${$IMAGE_VAR:-}"
eval "opts=\${$OPTIONS_VAR:-}"
# shellcheck disable=SC2154
[ -z "$image" ] && exit 0
ok=0
case "$image" in
    */../*|*/..) ok=0 ;;
    /*) for prefix in $ALLOWED_PATHS; do
            case "$image" in "$prefix"*) ok=1 ;; esac
        done ;;
    *)  for prefix in $ALLOWED_REGISTRIES; do
            case "$image" in "$prefix"*) ok=1 ;; esac
        done ;;
esac
if [ "$ok" = 0 ]; then
    reject "Container image '$image' is not from an approved location." \
        "Allowed: $ALLOWED_REGISTRIES $ALLOWED_PATHS"
fi
# shellcheck disable=SC2154
for word in $opts; do
    for blocked in $BLOCKED_OPTIONS; do
        case "$word" in "$blocked"*) reject "Container option '$word' is not allowed." ;; esac
    done
done
exit 0
