---
layout: script
title: "Report recent OOM kills per host to LSF with an elim"
seo_title: "Report recent OOM kills per host to LSF with an elim"
description: "LSF elim that reads the kernel's oom_kill counter from /proc/vmstat and reports how many OOM kills happened on each host in the last reporting window."
summary: "When the kernel OOM killer fires, jobs die with a bare exit code and users assume the host crashed. An index that shows which hosts are killing processes right now points straight at memory overcommit."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: load-indices
category_title: "External load indices (elim)"
kind_label: "LSF elim"
code_language: bash
filename: "oom-kill-count-elim.sh"
download: /assets/lsf-scripts/oom-kill-count-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf oom kill elim", "lsf host out of memory detect", "lsf memory overcommit load index", "lsf jobs killed exit 137"]
related:
  - { slug: memory-errors-elim, title: "Report memory error counts to LSF with an elim" }
  - { slug: require-memory-request, title: "Require a memory request on every LSF job" }
  - { slug: cpu-temperature-elim, title: "Report CPU temperature to LSF with an elim" }
  - { slug: scratch-free-space-elim, title: "Report free local scratch space to LSF with an elim" }
  - { slug: node-power-elim, title: "Report host power draw to LSF with an elim" }
---
{% raw %}
## What it does

- Exits with ELIM_ABORT_VALUE where the resource is not expected or the kernel has no oom_kill counter.
- Every INTERVAL seconds reads the cumulative counter and subtracts the previous reading.
- Reports the difference as oom_kills.

## The script

[Download oom-kill-count-elim.sh](/assets/lsf-scripts/oom-kill-count-elim.sh){: .download-link} 45 lines, Bash.

```bash
#!/bin/bash
# oom-kill-count-elim.sh - Report recent OOM kills per host to LSF with an elim
#
# When the kernel OOM killer fires, jobs die with a bare exit code and users
# assume the host crashed. An index that shows which hosts are killing
# processes right now points straight at memory overcommit.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="oom_kills"
# File holding the oom_kill counter.
VMSTAT="/proc/vmstat"
# Seconds between reports (not less than 15).
INTERVAL=60
# ------------------------------------------------------------ END CONFIG

# LIM sets LSF_RESOURCES to the external resources it expects from this host.
# If none of ours is listed, exit with ELIM_ABORT_VALUE so MELIM does not
# restart this elim here.
if [ -n "${LSF_RESOURCES:-}" ]; then
    wanted=0
    for name in $RESOURCES; do
        case " $LSF_RESOURCES " in *" $name "*) wanted=1 ;; esac
    done
    [ "$wanted" = 1 ] || exit "${ELIM_ABORT_VALUE:-97}"
fi

read_count() {
    awk '$1 == "oom_kill" { print $2; found = 1 } END { if (!found) exit 1 }' "$VMSTAT" 2>/dev/null
}
previous=$(read_count) || exit "${ELIM_ABORT_VALUE:-97}"
while :; do
    current=$(read_count) || current=$previous
    delta=$((current - previous))
    [ "$delta" -lt 0 ] && delta=0
    previous=$current
    report="1 $RESOURCES $delta"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESOURCES` | `oom_kills` | Name of the resource, as defined in lsf.shared. |
| `VMSTAT` | `/proc/vmstat` | File holding the oom_kill counter. |
| `INTERVAL` | `60` | Seconds between reports (not less than 15). |

## Install

```
cp oom-kill-count-elim.sh $LSF_SERVERDIR/elim.oom
chmod 755 $LSF_SERVERDIR/elim.oom
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  oom_kills     Numeric  60        Y           (OOM kills in the last interval)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  oom_kills     [default]
lsadmin reconfig
badmin mbdrestart
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

## Things to know

- The oom_kill line in /proc/vmstat exists on Linux 4.13 and later.
- With cgroup memory limits, kills inside a job's cgroup are counted too; that is usually what you want to see.

{% endraw %}
