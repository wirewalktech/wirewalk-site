---
layout: script
title: "Drop the page cache after exclusive LSF jobs"
seo_title: "Drop the page cache after exclusive LSF jobs"
description: "LSF host-based post-exec script that syncs and drops the Linux page cache after jobs in exclusive queues, so the next job starts with clean memory."
summary: "After an I/O-heavy job most of a host's memory is page cache, spread unevenly across NUMA nodes, and the next job gets remote memory and runs slower. Dropping the cache between exclusive jobs removes that variation."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: node-setup-cleanup
category_title: "Pre-exec and post-exec"
kind_label: "LSF host post-exec"
code_language: bash
filename: "drop-page-cache-post-exec.sh"
download: /assets/lsf-scripts/drop-page-cache-post-exec.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf drop caches post-exec", "lsf page cache between jobs", "lsf numa memory fragmentation", "lsf performance variation between runs"]
related:
  - { slug: clean-user-files-in-tmp, title: "Clean a user's /tmp and /dev/shm files after LSF jobs" }
  - { slug: kill-stray-job-processes, title: "Kill processes an LSF job left behind on its hosts" }
  - { slug: set-cpu-governor-pre-post, title: "Switch the CPU governor around exclusive LSF jobs" }
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory in an LSF pre-exec" }
  - { slug: block-exclusive-jobs, title: "Block bsub -x exclusive jobs outside chosen LSF queues" }
---
{% raw %}
## What it does

- Acts only when the job's queue is in EXCLUSIVE_QUEUES, where no other job shares the host.
- Runs sync, then writes DROP_VALUE to the kernel's drop_caches file.
- Exits 0 whatever happens, so a failure never affects job completion.

## The script

[Download drop-page-cache-post-exec.sh](/assets/lsf-scripts/drop-page-cache-post-exec.sh){: .download-link} 28 lines, Bash.

```bash
#!/bin/bash
# drop-page-cache-post-exec.sh - Drop the page cache after exclusive LSF jobs
#
# After an I/O-heavy job most of a host's memory is page cache, spread
# unevenly across NUMA nodes, and the next job gets remote memory and runs
# slower. Dropping the cache between exclusive jobs removes that variation.
#
# Kind: LSF host post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues whose jobs have hosts to themselves.
EXCLUSIVE_QUEUES="wholehost benchmark"
# Kernel control file.
DROP_FILE="/proc/sys/vm/drop_caches"
# 1 = page cache, 2 = dentries and inodes, 3 = both.
DROP_VALUE=3
# ------------------------------------------------------------ END CONFIG

case " $EXCLUSIVE_QUEUES " in
    *" ${LSB_QUEUE:-} "*) ;;
    *) exit 0 ;;
esac
[ -n "${LSB_QUEUE:-}" ] || exit 0
sync
echo "$DROP_VALUE" > "$DROP_FILE" 2>/dev/null
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `EXCLUSIVE_QUEUES` | `wholehost benchmark` | Space-separated queues whose jobs have hosts to themselves. |
| `DROP_FILE` | `/proc/sys/vm/drop_caches` | Kernel control file. |
| `DROP_VALUE` | `3` | 1 = page cache, 2 = dentries and inodes, 3 = both. |

## Install

```
cp drop-page-cache-post-exec.sh /shared/lsf/scripts/drop-page-cache-post-exec.sh && chmod 755 /shared/lsf/scripts/drop-page-cache-post-exec.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
HOST_POST_EXEC = /shared/lsf/scripts/drop-page-cache-post-exec.sh
badmin reconfig
# lsf.sudoers: this script needs root, so pre- and post-exec must run as root
LSB_PRE_POST_EXEC_USER=root
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- On hosts shared between jobs this would slow everyone's I/O, which is why it is limited to exclusive queues.
- With a lot of dirty data the sync can take tens of seconds and delays the host becoming free.

{% endraw %}
