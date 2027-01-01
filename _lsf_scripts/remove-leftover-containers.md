---
layout: script
title: "Remove containers an LSF job left running"
seo_title: "Remove containers an LSF job left running"
description: "LSF host-based post-exec script that lists containers labeled with the ended job's ID through the docker or podman CLI and force-removes them."
summary: "Containers started through a daemon-based runtime are children of the daemon, not of the job, so they keep running after LSF has cleaned up the job's own processes. This post-exec removes them by label."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: containers
category_title: "Containers"
kind_label: "LSF host post-exec"
code_language: bash
filename: "remove-leftover-containers.sh"
download: /assets/lsf-scripts/remove-leftover-containers.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf docker container cleanup", "lsf podman leftover containers", "lsf post-exec remove containers", "lsf container still running after job"]
related:
  - { slug: validate-container-image, title: "Restrict LSF container jobs to approved image locations" }
  - { slug: apptainer-job-starter, title: "LSF job starter that runs jobs inside an Apptainer image" }
  - { slug: kill-stray-job-processes, title: "Kill processes an LSF job left behind on its hosts" }
  - { slug: hold-jobs-crossing-maintenance, title: "Keep LSF jobs from running into a maintenance window" }
---
{% raw %}
## What it does

- Asks the container CLI for containers whose label matches the job ID.
- Force-removes each one found.
- Does nothing on hosts without the runtime and always exits 0.

## The script

[Download remove-leftover-containers.sh](/assets/lsf-scripts/remove-leftover-containers.sh){: .download-link} 31 lines, Bash.

```bash
#!/bin/bash
# remove-leftover-containers.sh - Remove containers an LSF job left running
#
# Containers started through a daemon-based runtime are children of the
# daemon, not of the job, so they keep running after LSF has cleaned up the
# job's own processes. This post-exec removes them by label.
#
# Kind: LSF host post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Container CLI: docker or podman.
RUNTIME="docker"
# Label your launch wrapper puts on containers, with the job ID as value.
LABEL="lsf_jobid"
# ------------------------------------------------------------ END CONFIG

# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi

[ -n "${LSB_JOBID:-}" ] || exit 0
command -v "$RUNTIME" > /dev/null 2>&1 || exit 0
ids=$("$RUNTIME" ps -a -q --filter "label=$LABEL=$job_tag" 2>/dev/null) || exit 0
for id in $ids; do
    "$RUNTIME" rm -f "$id" > /dev/null 2>&1
done
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RUNTIME` | `docker` | Container CLI: docker or podman. |
| `LABEL` | `lsf_jobid` | Label your launch wrapper puts on containers, with the job ID as value. |

## Install

```
cp remove-leftover-containers.sh /shared/lsf/scripts/remove-leftover-containers.sh && chmod 755 /shared/lsf/scripts/remove-leftover-containers.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
HOST_POST_EXEC = /shared/lsf/scripts/remove-leftover-containers.sh
badmin reconfig
# lsf.sudoers: this script needs root, so pre- and post-exec must run as root
LSB_PRE_POST_EXEC_USER=root
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- It only finds containers that carry the label, so whatever starts containers must add --label lsf_jobid=$LSB_JOBID.
- Containers that LSF itself launches through an application profile are tracked by LSF; this is for containers users start from job scripts.

{% endraw %}
