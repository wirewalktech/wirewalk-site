---
layout: script
title: "Report missing filesystem mounts to LSF with an elim"
seo_title: "Report missing filesystem mounts to LSF with an elim"
description: "LSF elim that reports 1 or 0 per host depending on whether all required filesystems are mounted, so queues can select only hosts with working mounts."
summary: "A host that loses a shared filesystem keeps accepting jobs and fails them all. With a load index that turns 0 when a mount is missing, a queue-level select keeps jobs away without anyone closing the host by hand."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: load-indices
category_title: "External load indices (elim)"
kind_label: "LSF elim"
code_language: bash
filename: "filesystem-mounted-elim.sh"
download: /assets/lsf-scripts/filesystem-mounted-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf elim filesystem check", "lsf host missing mount", "lsf black hole host elim", "lsf select healthy hosts"]
related:
  - { slug: check-filesystems-pre-exec, title: "Check required filesystems in an LSF pre-exec" }
  - { slug: filesystem-latency-elim, title: "Report shared filesystem latency to LSF with an elim" }
  - { slug: close-hosts-on-failed-health, title: "Close LSF hosts that fail a health check and reopen them" }
  - { slug: infiniband-link-elim, title: "Report InfiniBand link state to LSF with an elim" }
  - { slug: flexlm-license-elim, title: "Report free FlexLM license seats to LSF with an elim" }
---
{% raw %}
## What it does

- Exits with ELIM_ABORT_VALUE on hosts where the resource is not expected.
- Every INTERVAL seconds tests each path in REQUIRED_MOUNTS with mountpoint, under a timeout so a hung mount cannot stall the elim.
- Reports fs_ok as 1 when all are mounted and 0 otherwise.

## The script

[Download filesystem-mounted-elim.sh](/assets/lsf-scripts/filesystem-mounted-elim.sh){: .download-link} 43 lines, Bash.

```bash
#!/bin/bash
# filesystem-mounted-elim.sh - Report missing filesystem mounts to LSF with an elim
#
# A host that loses a shared filesystem keeps accepting jobs and fails them
# all. With a load index that turns 0 when a mount is missing, a queue-level
# select keeps jobs away without anyone closing the host by hand.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="fs_ok"
# Space-separated paths that must be mount points.
REQUIRED_MOUNTS="/home /scratch"
# Seconds allowed for each mount test.
CHECK_TIMEOUT=10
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

while :; do
    ok=1
    for path in $REQUIRED_MOUNTS; do
        timeout "$CHECK_TIMEOUT" mountpoint -q "$path" 2>/dev/null || ok=0
    done
    report="1 $RESOURCES $ok"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESOURCES` | `fs_ok` | Name of the resource, as defined in lsf.shared. |
| `REQUIRED_MOUNTS` | `/home /scratch` | Space-separated paths that must be mount points. |
| `CHECK_TIMEOUT` | `10` | Seconds allowed for each mount test. |
| `INTERVAL` | `60` | Seconds between reports (not less than 15). |

## Install

```
cp filesystem-mounted-elim.sh $LSF_SERVERDIR/elim.fsok
chmod 755 $LSF_SERVERDIR/elim.fsok
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  fs_ok         Numeric  60        N           (1 if required filesystems are mounted)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  fs_ok         [default]
lsadmin reconfig
badmin mbdrestart
# lsb.queues, to keep jobs off hosts with a missing mount:
#   RES_REQ = select[fs_ok==1]
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

## Things to know

- Until the first report arrives after a LIM restart the value is unavailable and hosts do not match the select; expect a short gap.
- Automounted paths are not mount points until used; list the parent mount instead.

{% endraw %}
