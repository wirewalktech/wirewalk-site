---
layout: script
title: "Report InfiniBand link state to LSF with an elim"
seo_title: "Report InfiniBand link state to LSF with an elim"
description: "LSF elim that reports the number of InfiniBand ports in the ACTIVE state on each host as an external load index read from sysfs."
summary: "A host with a dead fabric port runs serial jobs normally but hangs every MPI job that includes it. Reporting the active port count lets parallel queues select only hosts with a working link."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: load-indices
category_title: "External load indices (elim)"
kind_label: "LSF elim"
code_language: bash
filename: "infiniband-link-elim.sh"
download: /assets/lsf-scripts/infiniband-link-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf infiniband elim", "lsf mpi job hangs bad host", "lsf ib link state resource", "lsf fabric health load index"]
related:
  - { slug: filesystem-mounted-elim, title: "Report missing filesystem mounts to LSF with an elim" }
  - { slug: memory-errors-elim, title: "Report memory error counts to LSF with an elim" }
  - { slug: check-elim-output, title: "Validate the output of an LSF elim before installing it" }
  - { slug: filesystem-latency-elim, title: "Report shared filesystem latency to LSF with an elim" }
  - { slug: flexlm-license-elim, title: "Report free FlexLM license seats to LSF with an elim" }
---
{% raw %}
## What it does

- Exits with ELIM_ABORT_VALUE where the resource is not expected or the host has no InfiniBand devices.
- Every INTERVAL seconds reads the state file of each port under sysfs.
- Reports the number of ports whose state contains ACTIVE as ib_active.

## The script

[Download infiniband-link-elim.sh](/assets/lsf-scripts/infiniband-link-elim.sh){: .download-link} 51 lines, Bash.

```bash
#!/bin/bash
# infiniband-link-elim.sh - Report InfiniBand link state to LSF with an elim
#
# A host with a dead fabric port runs serial jobs normally but hangs every MPI
# job that includes it. Reporting the active port count lets parallel queues
# select only hosts with a working link.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="ib_active"
# sysfs files holding the port state, for example '4: ACTIVE'.
PORT_GLOB="/sys/class/infiniband/*/ports/*/state"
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

has_ports() {
    # shellcheck disable=SC2086
    for f in $PORT_GLOB; do
        [ -e "$f" ] && return 0
    done
    return 1
}
has_ports || exit "${ELIM_ABORT_VALUE:-97}"
while :; do
    active=0
    # shellcheck disable=SC2086
    for f in $PORT_GLOB; do
        [ -r "$f" ] || continue
        grep -q ACTIVE "$f" 2>/dev/null && active=$((active + 1))
    done
    report="1 $RESOURCES $active"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESOURCES` | `ib_active` | Name of the resource, as defined in lsf.shared. |
| `PORT_GLOB` | `/sys/class/infiniband/*/ports/*/state` | sysfs files holding the port state, for example '4: ACTIVE'. |
| `INTERVAL` | `60` | Seconds between reports (not less than 15). |

## Install

```
cp infiniband-link-elim.sh $LSF_SERVERDIR/elim.iblink
chmod 755 $LSF_SERVERDIR/elim.iblink
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  ib_active     Numeric  60        N           (InfiniBand ports in ACTIVE state)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  ib_active     [default]
lsadmin reconfig
badmin mbdrestart
# lsb.queues for the MPI queue:  RES_REQ = select[ib_active>=1]
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

## Things to know

- An ACTIVE port can still run at reduced width or speed; check rate and error counters separately if that matters.

{% endraw %}
