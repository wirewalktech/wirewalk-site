---
layout: script
title: "Keep a copy of every LSF job script"
seo_title: "Keep a copy of every LSF job script"
description: "LSF pre-exec script that copies the job file LSF created for the job into a per-user archive directory before the job runs, named by job ID."
summary: "When a user asks why a job from last month behaved differently, the script they submitted has usually been edited since. Keeping the job file as it was at run time answers the question."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: audit-notify
category_title: "Audit logging and notifications"
kind_label: "LSF pre-exec"
code_language: bash
filename: "save-job-script-copy.sh"
download: /assets/lsf-scripts/save-job-script-copy.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf save job script", "lsf archive submitted scripts", "lsf LSB_JOBFILENAME", "lsf what did the job run"]
related:
  - { slug: write-job-end-record, title: "Write a JSON record when each LSF job ends" }
  - { slug: log-submissions-as-json, title: "Log every LSF submission, accepted or failed, to syslog" }
  - { slug: audit-job-start-eexec, title: "Log LSF job starts on the execution host with eexec" }
  - { slug: mail-admin-on-job-failure, title: "Mail LSF admins when jobs end with chosen exit codes" }
  - { slug: require-single-host-span, title: "Keep LSF jobs in the SMP queue on one host" }
---
{% raw %}
## What it does

- Reads the path of the job file from LSB_JOBFILENAME.
- Copies it to ARCHIVE_ROOT/user/jobid, creating the user's directory on first use.
- Always exits 0: failing to archive must not stop or requeue the job.

## The script

[Download save-job-script-copy.sh](/assets/lsf-scripts/save-job-script-copy.sh){: .download-link} 34 lines, Bash.

```bash
#!/bin/bash
# save-job-script-copy.sh - Keep a copy of every LSF job script
#
# When a user asks why a job from last month behaved differently, the script
# they submitted has usually been edited since. Keeping the job file as it was
# at run time answers the question.
#
# Kind: LSF pre-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Shared directory for archived job files. Users need to be able to create
# their own subdirectory (mode 1777), or pre-create one per user.
ARCHIVE_ROOT="/shared/lsf/job_scripts"
# Job files larger than this are not copied.
MAX_BYTES=1048576
# ------------------------------------------------------------ END CONFIG

# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi

src=${LSB_JOBFILENAME:-}
[ -n "$src" ] && [ -r "$src" ] || exit 0
size=$(wc -c < "$src" 2>/dev/null || echo 0)
[ "$size" -le "$MAX_BYTES" ] || exit 0
dest="$ARCHIVE_ROOT/$(id -un)"
umask 077
mkdir -p "$dest" 2>/dev/null || exit 0
cp -p -- "$src" "$dest/$job_tag" 2>/dev/null
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ARCHIVE_ROOT` | `/shared/lsf/job_scripts` | Shared directory for archived job files. Users need to be able to create their own subdirectory (mode 1777), or pre-create one per user. |
| `MAX_BYTES` | `1048576` | Job files larger than this are not copied. |

## Install

```
cp save-job-script-copy.sh /shared/lsf/scripts/save-job-script-copy.sh && chmod 755 /shared/lsf/scripts/save-job-script-copy.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
PRE_EXEC = /shared/lsf/scripts/save-job-script-copy.sh
badmin reconfig
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- The environment variable reference describes LSB_JOBFILENAME as the path to the batch job script file. Check on one host what that file contains on your version (the user's script, or an LSF wrapper around the command) before relying on the archive.
- The archive grows without bound; prune it by age.

{% endraw %}
