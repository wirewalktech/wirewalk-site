---
layout: script
title: "Clean a user's /tmp and /dev/shm files after LSF jobs"
seo_title: "Clean a user's /tmp and /dev/shm files after LSF jobs"
description: "LSF host-based post-exec script that removes the job owner's files from /tmp and /dev/shm on each execution host once that user has no processes left."
summary: "Files left in /dev/shm use memory until the host reboots, and /tmp fills until jobs fail. This post-exec clears a user's files when their last process on the host is gone, so other jobs of the same user are not disturbed."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: node-setup-cleanup
category_title: "Pre-exec and post-exec"
kind_label: "LSF host post-exec"
code_language: bash
filename: "clean-user-files-in-tmp.sh"
download: /assets/lsf-scripts/clean-user-files-in-tmp.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf clean /dev/shm after job", "lsf post-exec clean tmp", "lsf host memory used by shm", "lsf tmp full"]
related:
  - { slug: remove-job-scratch-dir, title: "Remove the per-job scratch directory in an LSF post-exec" }
  - { slug: kill-stray-job-processes, title: "Kill processes an LSF job left behind on its hosts" }
  - { slug: drop-page-cache-post-exec, title: "Drop the page cache after exclusive LSF jobs" }
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory in an LSF pre-exec" }
  - { slug: lock-project-on-bmod, title: "Lock the LSF project and user group after submission" }
---
{% raw %}
## What it does

- Takes the job owner from the job environment and skips system accounts.
- Does nothing if the user still has a process on the host.
- Deletes files and directories owned by that user directly under each directory in CLEAN_DIRS.

## The script

[Download clean-user-files-in-tmp.sh](/assets/lsf-scripts/clean-user-files-in-tmp.sh){: .download-link} 32 lines, Bash.

```bash
#!/bin/bash
# clean-user-files-in-tmp.sh - Clean a user's /tmp and /dev/shm files after LSF jobs
#
# Files left in /dev/shm use memory until the host reboots, and /tmp fills
# until jobs fail. This post-exec clears a user's files when their last
# process on the host is gone, so other jobs of the same user are not
# disturbed.
#
# Kind: LSF host post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated directories to clean.
CLEAN_DIRS="/tmp /dev/shm /var/tmp"
# Never clean files of users below this UID.
MIN_UID=1000
# pgrep command.
PGREP="pgrep"
# ------------------------------------------------------------ END CONFIG

user=${USER:-$(id -un)}
uid=$(id -u "$user" 2>/dev/null) || exit 0
[ "$uid" -ge "$MIN_UID" ] || exit 0
# Other processes of this user (another job, an ssh session): leave files alone.
others=$("$PGREP" -u "$uid" 2>/dev/null | grep -vx -e "$$" -e "$PPID" | head -n 1)
[ -n "$others" ] && exit 0
for top in $CLEAN_DIRS; do
    [ -d "$top" ] || continue
    find "$top" -mindepth 1 -maxdepth 1 -user "$uid" -exec rm -rf -- {} + 2>/dev/null
done
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `CLEAN_DIRS` | `/tmp /dev/shm /var/tmp` | Space-separated directories to clean. |
| `MIN_UID` | `1000` | Never clean files of users below this UID. |
| `PGREP` | `pgrep` | pgrep command. |

## Install

```
cp clean-user-files-in-tmp.sh /shared/lsf/scripts/clean-user-files-in-tmp.sh && chmod 755 /shared/lsf/scripts/clean-user-files-in-tmp.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
HOST_POST_EXEC = /shared/lsf/scripts/clean-user-files-in-tmp.sh
badmin reconfig
# Works as the job owner (default) because it only removes that user's files.
# If pre- and post-exec run as root on your cluster, check that USER still names the job owner.
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- The job owner is taken from USER in the job environment. When post-exec runs as root through lsf.sudoers, confirm which variable carries the owner on your version before enabling.
- A user logged in over ssh counts as active, so their files stay.

{% endraw %}
