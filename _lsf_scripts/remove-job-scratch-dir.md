---
layout: script
title: "Remove the per-job scratch directory in an LSF post-exec"
seo_title: "Remove the per-job scratch directory in an LSF post-exec"
description: "LSF queue-level post-exec script that deletes the job's private scratch directory after the job ends, with guards against removing the wrong path."
summary: "Local scratch fills within days if job directories are not removed, and the next job then fails for lack of space. This post-exec removes each job's directory when the job leaves the host."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: node-setup-cleanup
category_title: "Pre-exec and post-exec"
kind_label: "LSF post-exec"
code_language: bash
filename: "remove-job-scratch-dir.sh"
download: /assets/lsf-scripts/remove-job-scratch-dir.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf POST_EXEC clean scratch", "lsf delete job scratch", "lsf post-exec example", "lsf local disk full after jobs"]
related:
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory in an LSF pre-exec" }
  - { slug: clean-user-files-in-tmp, title: "Clean a user's /tmp and /dev/shm files after LSF jobs" }
  - { slug: scratch-free-space-elim, title: "Report free local scratch space to LSF with an elim" }
  - { slug: kill-stray-job-processes, title: "Kill processes an LSF job left behind on its hosts" }
  - { slug: block-user-pre-exec, title: "Block job-level pre-exec and post-exec commands in LSF" }
---
{% raw %}
## What it does

- Rebuilds the same path the pre-exec created from the user name, job ID and array index.
- Refuses to act unless the path is a real directory below SCRATCH_ROOT and not a symbolic link.
- Removes the tree; keeps it when the job failed and KEEP_ON_FAILURE is 1, or when the job was requeued.

## The script

[Download remove-job-scratch-dir.sh](/assets/lsf-scripts/remove-job-scratch-dir.sh){: .download-link} 35 lines, Bash.

```bash
#!/bin/bash
# remove-job-scratch-dir.sh - Remove the per-job scratch directory in an LSF post-exec
#
# Local scratch fills within days if job directories are not removed, and the
# next job then fails for lack of space. This post-exec removes each job's
# directory when the job leaves the host.
#
# Kind: LSF post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Host-local directory that holds per-user, per-job directories.
SCRATCH_ROOT="/scratch/local"
# Set to 1 to keep the directory when the job exited non-zero.
KEEP_ON_FAILURE=0
# ------------------------------------------------------------ END CONFIG

# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi

[ -n "${LSB_JOBID:-}" ] || exit 0
dir="$SCRATCH_ROOT/$(id -un)/$job_tag"
[ -d "$dir" ] && [ ! -L "$dir" ] || exit 0
case "$dir" in "$SCRATCH_ROOT"/*/*) ;; *) exit 0 ;; esac
# A requeued job will run again and may be given the same host.
[ -n "${LSB_JOBPEND:-}" ] && exit 0
if [ "$KEEP_ON_FAILURE" = 1 ] && [ "${LSB_JOBEXIT_STAT:-0}" != "0" ]; then
    exit 0
fi
rm -rf -- "$dir"
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SCRATCH_ROOT` | `/scratch/local` | Host-local directory that holds per-user, per-job directories. |
| `KEEP_ON_FAILURE` | `0` | Set to 1 to keep the directory when the job exited non-zero. |

## Install

```
cp remove-job-scratch-dir.sh /shared/lsf/scripts/remove-job-scratch-dir.sh && chmod 755 /shared/lsf/scripts/remove-job-scratch-dir.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
POST_EXEC = /shared/lsf/scripts/remove-job-scratch-dir.sh
badmin reconfig
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- POST_EXEC runs on the first execution host only; use HOST_POST_EXEC for multi-host jobs.
- If the execution host crashes, the post-exec never runs. Add a periodic sweep for old directories.

{% endraw %}
