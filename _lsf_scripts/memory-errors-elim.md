---
layout: script
title: "Report memory error counts to LSF with an elim"
seo_title: "Report memory error counts to LSF with an elim"
description: "LSF elim that reports uncorrectable and correctable memory error counts from the kernel EDAC counters as external load indices for each host."
summary: "A failing DIMM first shows as a rising count of corrected errors and then as uncorrected ones that crash jobs or corrupt results. Publishing the EDAC counters lets queues avoid such hosts and lets you alert on the trend."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: load-indices
category_title: "External load indices (elim)"
kind_label: "LSF elim"
code_language: bash
filename: "memory-errors-elim.sh"
download: /assets/lsf-scripts/memory-errors-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf memory errors elim", "lsf edac load index", "lsf ecc dimm failure host", "lsf host health memory"]
related:
  - { slug: gpu-health-elim, title: "Report GPU temperature and ECC errors to LSF with an elim" }
  - { slug: oom-kill-count-elim, title: "Report recent OOM kills per host to LSF with an elim" }
  - { slug: close-hosts-on-failed-health, title: "Close LSF hosts that fail a health check and reopen them" }
  - { slug: filesystem-latency-elim, title: "Report shared filesystem latency to LSF with an elim" }
  - { slug: flexlm-license-elim, title: "Report free FlexLM license seats to LSF with an elim" }
---
{% raw %}
## What it does

- Exits with ELIM_ABORT_VALUE where the resources are not expected or the host has no EDAC counters.
- Every INTERVAL seconds sums ue_count and ce_count over all memory controllers.
- Reports them as mem_ue and mem_ce.

## The script

[Download memory-errors-elim.sh](/assets/lsf-scripts/memory-errors-elim.sh){: .download-link} 45 lines, Bash.

```bash
#!/bin/bash
# memory-errors-elim.sh - Report memory error counts to LSF with an elim
#
# A failing DIMM first shows as a rising count of corrected errors and then as
# uncorrected ones that crash jobs or corrupt results. Publishing the EDAC
# counters lets queues avoid such hosts and lets you alert on the trend.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Names of the two resources, in this order, as defined in lsf.shared.
RESOURCES="mem_ue mem_ce"
# Directory holding the mc* memory controller directories.
EDAC_DIR="/sys/devices/system/edac/mc"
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

ls "$EDAC_DIR"/mc*/ue_count > /dev/null 2>&1 || exit "${ELIM_ABORT_VALUE:-97}"
# shellcheck disable=SC2086
set -- $RESOURCES
ue_name=$1
ce_name=$2
total() {
    cat "$EDAC_DIR"/mc*/"$1" 2>/dev/null | awk '{ s += $1 } END { printf "%d", s }'
}
while :; do
    report="2 $ue_name $(total ue_count) $ce_name $(total ce_count)"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESOURCES` | `mem_ue mem_ce` | Names of the two resources, in this order, as defined in lsf.shared. |
| `EDAC_DIR` | `/sys/devices/system/edac/mc` | Directory holding the mc* memory controller directories. |
| `INTERVAL` | `300` | Seconds between reports (not less than 15). |

## Install

```
cp memory-errors-elim.sh $LSF_SERVERDIR/elim.memerr
chmod 755 $LSF_SERVERDIR/elim.memerr
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  mem_ue        Numeric  300       Y           (Uncorrectable memory errors since boot)
  mem_ce        Numeric  300       Y           (Correctable memory errors since boot)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  mem_ue        [default]
  mem_ce        [default]
lsadmin reconfig
badmin mbdrestart
# lsb.queues:  RES_REQ = select[mem_ue==0]
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

## Things to know

- EDAC counters exist only when the platform's EDAC driver is loaded, and they reset at boot.

{% endraw %}
