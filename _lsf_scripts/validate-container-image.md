---
layout: script
title: "Restrict LSF container jobs to approved image locations"
seo_title: "Restrict LSF container jobs to approved image locations"
description: "LSF esub that checks the container image named in the submission environment against approved registries and directories and blocks privileged options."
summary: "Container jobs that pull arbitrary images from the internet or pass options such as --privileged bypass the controls on the rest of your software stack. This esub accepts only images from places you list."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: containers
category_title: "Containers"
kind_label: "LSF esub"
code_language: bash
filename: "validate-container-image.sh"
download: /assets/lsf-scripts/validate-container-image.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf container image policy", "lsf apptainer registry allowlist", "lsf singularity jobs restrict", "lsf block privileged containers"]
related:
  - { slug: apptainer-job-starter, title: "LSF job starter that runs jobs inside an Apptainer image" }
  - { slug: remove-leftover-containers, title: "Remove containers an LSF job left running" }
  - { slug: clear-preload-variables, title: "Stop LD_PRELOAD leaking from login sessions into LSF jobs" }
  - { slug: restrict-mail-recipients, title: "Restrict LSF job mail to approved domains" }
---
{% raw %}
## What it does

- Reads the image reference from the environment variable named in IMAGE_VAR; the esub runs in the user's submission environment.
- Accepts image files under ALLOWED_PATHS and registry references that begin with an entry in ALLOWED_REGISTRIES.
- Rejects other images, and any word from BLOCKED_OPTIONS found in the options variable.

## The script

[Download validate-container-image.sh](/assets/lsf-scripts/validate-container-image.sh){: .download-link} 63 lines, Bash.

```bash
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
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `IMAGE_VAR` | `CONTAINER_IMAGE` | Environment variable that names the image. |
| `OPTIONS_VAR` | `CONTAINER_OPTS` | Environment variable with extra runtime options. |
| `ALLOWED_REGISTRIES` | `registry.example.org/ docker://registry.example.org/` | Space-separated registry prefixes. |
| `ALLOWED_PATHS` | `/apps/containers/ /project/` | Space-separated directory prefixes for image files. |
| `BLOCKED_OPTIONS` | `--privileged --cap-add --device --pid=host --net=host --fak…` | Space-separated runtime options users may not pass. |

## Install

```
cp validate-container-image.sh $LSF_SERVERDIR/esub.ctrimage
chmod 755 $LSF_SERVERDIR/esub.ctrimage
# per job:        bsub -a ctrimage ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="ctrimage"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The variable names are a site convention shared with the job starter that launches the container. Users who call the container runtime themselves inside the job script are not covered.
- LSF has its own container support configured per application profile, where the administrator fixes the image; prefer that where users do not need to choose images.

{% endraw %}
