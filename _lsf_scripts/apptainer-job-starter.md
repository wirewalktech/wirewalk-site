---
layout: script
title: "LSF job starter that runs jobs inside an Apptainer image"
seo_title: "LSF job starter that runs jobs inside an Apptainer image"
description: "LSF queue-level job starter that runs the user's command inside the Apptainer image named in the job environment, binding the site's shared filesystems."
summary: "Users want to run their command in a container without wrapping every job script in the runtime's syntax. With this starter on a queue, setting one environment variable at submission is enough."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: containers
category_title: "Containers"
kind_label: "LSF job starter"
code_language: bash
filename: "apptainer-job-starter.sh"
download: /assets/lsf-scripts/apptainer-job-starter.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf apptainer job starter", "lsf singularity jobs", "lsf run job in container", "lsf JOB_STARTER container"]
related:
  - { slug: validate-container-image, title: "Restrict LSF container jobs to approved image locations" }
  - { slug: remove-leftover-containers, title: "Remove containers an LSF job left running" }
  - { slug: module-environment-starter, title: "LSF job starter that gives jobs a clean module environment" }
  - { slug: low-priority-nice-starter, title: "LSF job starter that runs scavenger jobs at low priority" }
---
{% raw %}
## What it does

- Reads the image path from the environment variable named in IMAGE_VAR; without it the command runs natively.
- Checks that the image is readable and fails the job with a clear message if not.
- Runs the command with apptainer exec, binding BIND_PATHS and adding --nv when the job has GPUs.

## The script

[Download apptainer-job-starter.sh](/assets/lsf-scripts/apptainer-job-starter.sh){: .download-link} 45 lines, Bash.

```bash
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
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `IMAGE_VAR` | `CONTAINER_IMAGE` | Environment variable that names the image. |
| `APPTAINER` | `apptainer` | Runtime command: apptainer or singularity. |
| `BIND_PATHS` | `/home,/scratch,/project` | Comma-separated paths to bind into the container. |
| `GPU_FLAG` | `--nv` | Flag added when the job has GPUs assigned. |

## Install

```
cp apptainer-job-starter.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/apptainer-job-starter.sh
# lsb.queues, inside the container queue's Begin Queue ... End Queue:
JOB_STARTER = /shared/lsf/scripts/apptainer-job-starter.sh "%USRCMD"
badmin reconfig
# users:  CONTAINER_IMAGE=/apps/containers/pytorch.sif bsub -q containers python train.py
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- The starter trusts the image variable; pair it with the image validation esub, or fix the image in the starter for queues where users must not choose.
- CUDA_VISIBLE_DEVICES as the sign of a GPU job assumes LSF sets it for GPU jobs on your cluster, which depends on your GPU configuration.
- LSF's built-in container support through application profiles is the supported route for Docker and for site-fixed images.

{% endraw %}
