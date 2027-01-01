---
layout: script
title: "Check required filesystems in an LSF pre-exec"
seo_title: "Check required filesystems in an LSF pre-exec"
description: "LSF pre-exec script that verifies required mount points and the user's home directory on the execution host and requeues the job if any is missing."
summary: "A host that lost its shared filesystem accepts jobs and fails each one in seconds, draining the queue. This pre-exec tests the mounts first; when it fails, LSF puts the job back and tries another host."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: health-checks
category_title: "Host health checks"
kind_label: "LSF pre-exec"
code_language: bash
filename: "check-filesystems-pre-exec.sh"
download: /assets/lsf-scripts/check-filesystems-pre-exec.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf check mount before job", "lsf pre-exec filesystem check", "lsf black hole host", "lsf requeue job bad host"]
related:
  - { slug: check-gpus-pre-exec, title: "Check GPU health in an LSF pre-exec" }
  - { slug: close-hosts-on-failed-health, title: "Close LSF hosts that fail a health check and reopen them" }
  - { slug: filesystem-mounted-elim, title: "Report missing filesystem mounts to LSF with an elim" }
  - { slug: block-user-pre-exec, title: "Block job-level pre-exec and post-exec commands in LSF" }
---
{% raw %}
## What it does

- Checks that every path in REQUIRED_MOUNTS is a mount point.
- Optionally checks that the user's home directory exists and is writable.
- On failure, writes a marker file for the host-closing tool, and exits non-zero so the job is requeued.

## The script

[Download check-filesystems-pre-exec.sh](/assets/lsf-scripts/check-filesystems-pre-exec.sh){: .download-link} 38 lines, Bash.

```bash
#!/bin/bash
# check-filesystems-pre-exec.sh - Check required filesystems in an LSF pre-exec
#
# A host that lost its shared filesystem accepts jobs and fails each one in
# seconds, draining the queue. This pre-exec tests the mounts first; when it
# fails, LSF puts the job back and tries another host.
#
# Kind: LSF pre-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated paths that must be mount points.
REQUIRED_MOUNTS="/home /scratch"
# Also require a writable home directory.
CHECK_HOME=1
# Directory where a failure marker is left for a root-run health tool to act
# on. Must exist and be mode 1777.
MARKER_DIR="/var/tmp/lsf_health"
# ------------------------------------------------------------ END CONFIG

fail() {
    if [ -d "$MARKER_DIR" ]; then
        echo "$(date +%s) job ${LSB_JOBID:-?}: $1" > "$MARKER_DIR/fs_check_failed" 2>/dev/null
    fi
    echo "pre-exec on $(hostname): $1" >&2
    exit 1
}
for path in $REQUIRED_MOUNTS; do
    mountpoint -q "$path" || fail "$path is not mounted"
done
if [ "$CHECK_HOME" = 1 ]; then
    home=${HOME:-}
    if [ -z "$home" ] || [ ! -d "$home" ] || [ ! -w "$home" ]; then
        fail "home directory ${home:-unset} is missing or not writable"
    fi
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `REQUIRED_MOUNTS` | `/home /scratch` | Space-separated paths that must be mount points. |
| `CHECK_HOME` | `1` | Also require a writable home directory. |
| `MARKER_DIR` | `/var/tmp/lsf_health` | Directory where a failure marker is left for a root-run health tool to act on. Must exist and be mode 1777. |

## Install

```
cp check-filesystems-pre-exec.sh /shared/lsf/scripts/check-filesystems-pre-exec.sh && chmod 755 /shared/lsf/scripts/check-filesystems-pre-exec.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
PRE_EXEC = /shared/lsf/scripts/check-filesystems-pre-exec.sh
badmin reconfig
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- A pre-exec that fails on every host keeps the job circulating. Set LOCAL_MAX_PREEXEC_RETRY on the queue so a cluster-wide outage does not loop forever.
- The job owner cannot close a host; the marker file lets a root-run tool, such as the host-closing utility in this collection, do that.

{% endraw %}
