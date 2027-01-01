---
layout: script
title: "Create a per-job scratch directory in an LSF pre-exec"
seo_title: "Create a per-job scratch directory in an LSF pre-exec"
description: "LSF queue-level pre-exec script that creates a private scratch directory named after the job ID before the job starts and requeues the job if it cannot."
summary: "Jobs that share one scratch directory overwrite each other's files and leave debris nobody owns. A directory per job keeps runs apart and makes cleanup a single delete in the post-exec."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: node-setup-cleanup
category_title: "Pre-exec and post-exec"
kind_label: "LSF pre-exec"
code_language: bash
filename: "create-job-scratch-dir.sh"
download: /assets/lsf-scripts/create-job-scratch-dir.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf per job scratch directory", "lsf PRE_EXEC mkdir scratch", "lsf pre-exec example", "lsf local scratch per job"]
related:
  - { slug: remove-job-scratch-dir, title: "Remove the per-job scratch directory in an LSF post-exec" }
  - { slug: scratch-free-space-elim, title: "Report free local scratch space to LSF with an elim" }
  - { slug: check-filesystems-pre-exec, title: "Check required filesystems in an LSF pre-exec" }
  - { slug: kill-stray-job-processes, title: "Kill processes an LSF job left behind on its hosts" }
  - { slug: block-user-pre-exec, title: "Block job-level pre-exec and post-exec commands in LSF" }
---
{% raw %}
## What it does

- Builds the path SCRATCH_ROOT/user/jobid, with the array index appended for array elements.
- Creates it with mode 0700.
- Exits non-zero when creation fails, which makes LSF requeue the job for another host.

## The script

[Download create-job-scratch-dir.sh](/assets/lsf-scripts/create-job-scratch-dir.sh){: .download-link} 30 lines, Bash.

```bash
#!/bin/bash
# create-job-scratch-dir.sh - Create a per-job scratch directory in an LSF pre-exec
#
# Jobs that share one scratch directory overwrite each other's files and leave
# debris nobody owns. A directory per job keeps runs apart and makes cleanup a
# single delete in the post-exec.
#
# Kind: LSF pre-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Host-local directory that holds per-user, per-job directories. Users need
# write access to their own subdirectory or the root must be mode 1777.
SCRATCH_ROOT="/scratch/local"
# ------------------------------------------------------------ END CONFIG

# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi

dir="$SCRATCH_ROOT/$(id -un)/$job_tag"
umask 077    # the per-user parent and the job directory are both private
if ! mkdir -p "$dir" 2>/dev/null; then
    echo "pre-exec: cannot create $dir on $(hostname)" >&2
    exit 1
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SCRATCH_ROOT` | `/scratch/local` | Host-local directory that holds per-user, per-job directories. Users need write access to their own subdirectory or the root must be mode 1777. |

## Install

```
cp create-job-scratch-dir.sh /shared/lsf/scripts/create-job-scratch-dir.sh && chmod 755 /shared/lsf/scripts/create-job-scratch-dir.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
PRE_EXEC = /shared/lsf/scripts/create-job-scratch-dir.sh
badmin reconfig
# The job finds its directory as /scratch/local/$USER/$LSB_JOBID (plus .$LSB_JOBINDEX for arrays).
# A pre-exec cannot export variables into the job; set the path in a job starter if you want one.
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- PRE_EXEC runs on the first execution host only. For multi-host jobs use HOST_PRE_EXEC so every host gets the directory.
- Pre-exec output goes to /dev/null, so the error text is only visible if you redirect it in the script.

{% endraw %}
