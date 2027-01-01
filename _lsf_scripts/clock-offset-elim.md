---
layout: script
title: "Report each host's clock offset to LSF with an elim"
seo_title: "Report each host's clock offset to LSF with an elim"
description: "LSF elim that reads the system time offset from chronyc tracking on each host and reports it in milliseconds as an external load index."
summary: "Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes build tools rebuild everything. With the offset as a load index, drifting hosts are visible in lsload and can be excluded by a select."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: load-indices
category_title: "External load indices (elim)"
kind_label: "LSF elim"
code_language: bash
filename: "clock-offset-elim.sh"
download: /assets/lsf-scripts/clock-offset-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf clock drift elim", "lsf chrony load index", "lsf time sync host health", "lsf kerberos clock skew jobs fail"]
related:
  - { slug: filesystem-mounted-elim, title: "Report missing filesystem mounts to LSF with an elim" }
  - { slug: memory-errors-elim, title: "Report memory error counts to LSF with an elim" }
  - { slug: close-hosts-on-failed-health, title: "Close LSF hosts that fail a health check and reopen them" }
  - { slug: oom-kill-count-elim, title: "Report recent OOM kills per host to LSF with an elim" }
  - { slug: node-power-elim, title: "Report host power draw to LSF with an elim" }
---
{% raw %}
## What it does

- Exits with ELIM_ABORT_VALUE where the resource is not expected.
- Every INTERVAL seconds runs chronyc tracking and parses the System time line.
- Reports the absolute offset in milliseconds as clock_off_ms, or UNKNOWN_MS when chronyd does not answer.

## The script

[Download clock-offset-elim.sh](/assets/lsf-scripts/clock-offset-elim.sh){: .download-link} 42 lines, Bash.

```bash
#!/bin/bash
# clock-offset-elim.sh - Report each host's clock offset to LSF with an elim
#
# Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes
# build tools rebuild everything. With the offset as a load index, drifting
# hosts are visible in lsload and can be excluded by a select.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="clock_off_ms"
# chronyc command.
CHRONYC="chronyc"
# Value reported when the offset cannot be read.
UNKNOWN_MS=99999
# Seconds between reports (not less than 15).
INTERVAL=300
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

while :; do
    offset=$("$CHRONYC" tracking 2>/dev/null |
        awk '/^System time/ { printf "%d", $4 * 1000; found = 1 } END { if (!found) exit 1 }') ||
        offset=$UNKNOWN_MS
    report="1 $RESOURCES ${offset:-$UNKNOWN_MS}"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESOURCES` | `clock_off_ms` | Name of the resource, as defined in lsf.shared. |
| `CHRONYC` | `chronyc` | chronyc command. |
| `UNKNOWN_MS` | `99999` | Value reported when the offset cannot be read. |
| `INTERVAL` | `300` | Seconds between reports (not less than 15). |

## Install

```
cp clock-offset-elim.sh $LSF_SERVERDIR/elim.clock
chmod 755 $LSF_SERVERDIR/elim.clock
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  clock_off_ms  Numeric  300       Y           (Absolute clock offset from NTP in ms)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  clock_off_ms  [default]
lsadmin reconfig
badmin mbdrestart
# lsb.queues:  RES_REQ = select[clock_off_ms<1000]
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

{% endraw %}
