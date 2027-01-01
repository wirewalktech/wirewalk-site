---
layout: script
title: "Close LSF hosts that fail a health check and reopen them"
seo_title: "Close LSF hosts that fail a health check and reopen them"
description: "LSF admin utility for cron on each host: runs a health script, closes the host with badmin hclose and a comment when it fails, and reopens it on recovery."
summary: "Most sites have a host health script; the missing piece is the link to LSF. This tool runs the script, closes the host with the failure reason as the comment, and reopens only hosts that it closed itself."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: health-checks
category_title: "Host health checks"
kind_label: "LSF admin utility"
code_language: bash
filename: "close-hosts-on-failed-health.sh"
download: /assets/lsf-scripts/close-hosts-on-failed-health.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf close host automatically", "lsf badmin hclose script", "lsf node health check cron", "lsf host health integration"]
related:
  - { slug: check-filesystems-pre-exec, title: "Check required filesystems in an LSF pre-exec" }
  - { slug: check-gpus-pre-exec, title: "Check GPU health in an LSF pre-exec" }
  - { slug: filesystem-mounted-elim, title: "Report missing filesystem mounts to LSF with an elim" }
  - { slug: restrict-submit-hosts, title: "Allow LSF job submission only from login hosts" }
---
{% raw %}
## What it does

- Runs HEALTH_SCRIPT and also treats marker files left by the pre-exec checks as failures.
- On failure runs badmin hclose with the first line of the script's output as the comment and records a state file.
- On success, if the state file exists, runs badmin hopen and removes it; hosts closed by an administrator are left alone.

## The script

[Download close-hosts-on-failed-health.sh](/assets/lsf-scripts/close-hosts-on-failed-health.sh){: .download-link} 53 lines, Bash.

```bash
#!/bin/bash
# close-hosts-on-failed-health.sh - Close LSF hosts that fail a health check and reopen them
#
# Most sites have a host health script; the missing piece is the link to LSF.
# This tool runs the script, closes the host with the failure reason as the
# comment, and reopens only hosts that it closed itself.
#
# Kind: LSF admin utility
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Executable that exits 0 when the host is healthy and prints a reason
# otherwise.
HEALTH_SCRIPT="/opt/site/bin/node_health"
# Directory where pre-exec checks leave failure markers.
MARKER_DIR="/var/tmp/lsf_health"
# Remembers that this tool closed the host.
STATE_FILE="/var/run/lsf_health_closed"
# badmin command (source the LSF profile in the cron entry, or give a full
# path).
BADMIN="badmin"
# Seconds before the health script counts as hung.
TIMEOUT=60
# ------------------------------------------------------------ END CONFIG

host=$(hostname)
reason=""
if [ -x "$HEALTH_SCRIPT" ]; then
    out=$(timeout "$TIMEOUT" "$HEALTH_SCRIPT" 2>&1)
    rc=$?
    if [ "$rc" -ne 0 ]; then
        reason=$(printf '%s\n' "$out" | head -n 1)
        reason=${reason:-health script exit $rc}
    fi
fi
if [ -z "$reason" ] && [ -d "$MARKER_DIR" ]; then
    for marker in "$MARKER_DIR"/*_failed; do
        [ -e "$marker" ] || continue
        reason="pre-exec check: $(head -n 1 "$marker" | cut -d' ' -f2-)"
        break
    done
fi
if [ -n "$reason" ]; then
    if [ ! -e "$STATE_FILE" ]; then
        "$BADMIN" hclose -C "health: $reason" "$host" && echo "$reason" > "$STATE_FILE"
    fi
    exit 1
fi
if [ -e "$STATE_FILE" ]; then
    "$BADMIN" hopen -C "health: recovered" "$host" && rm -f -- "$STATE_FILE"
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `HEALTH_SCRIPT` | `/opt/site/bin/node_health` | Executable that exits 0 when the host is healthy and prints a reason otherwise. |
| `MARKER_DIR` | `/var/tmp/lsf_health` | Directory where pre-exec checks leave failure markers. |
| `STATE_FILE` | `/var/run/lsf_health_closed` | Remembers that this tool closed the host. |
| `BADMIN` | `badmin` | badmin command (source the LSF profile in the cron entry, or give a full path). |
| `TIMEOUT` | `60` | Seconds before the health script counts as hung. |

## Install

```
cp close-hosts-on-failed-health.sh /usr/local/sbin/lsf-health-close && chmod 755 /usr/local/sbin/lsf-health-close
mkdir -p -m 1777 /var/tmp/lsf_health
# /etc/cron.d/lsf-health on every execution host (root, or an LSF administrator account):
*/5 * * * * root . /shared/lsf/conf/profile.lsf && /usr/local/sbin/lsf-health-close
# after repairing a host, remove the pre-exec markers so it can reopen:
rm -f /var/tmp/lsf_health/*_failed
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- badmin hclose must be run by root or an LSF administrator, and the comment shows under ADMIN ACTION COMMENT in bhosts -l.
- Closing a host stops new jobs being dispatched there; check on your version how it treats jobs already running.
- A marker file keeps the host closed until someone removes it, which is deliberate: a human should look at a host that failed a pre-exec.

{% endraw %}
