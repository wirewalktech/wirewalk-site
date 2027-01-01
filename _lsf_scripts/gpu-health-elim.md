---
layout: script
title: "Report GPU temperature and ECC errors to LSF with an elim"
seo_title: "Report GPU temperature and ECC errors to LSF with an elim"
description: "LSF elim that reports the hottest GPU temperature and the count of uncorrected ECC errors per host as external load indices from nvidia-smi."
summary: "GPU faults usually show as rising temperatures or ECC counts before jobs begin to fail. Publishing both as load indices lets you see them in lsload, select against them in queues and alert on them."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: load-indices
category_title: "External load indices (elim)"
kind_label: "LSF elim"
code_language: bash
filename: "gpu-health-elim.sh"
download: /assets/lsf-scripts/gpu-health-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf gpu elim", "lsf gpu temperature load index", "lsf gpu ecc errors resource", "lsf nvidia-smi elim"]
related:
  - { slug: check-gpus-pre-exec, title: "Check GPU health in an LSF pre-exec" }
  - { slug: kill-leftover-gpu-processes, title: "Kill an LSF job's leftover GPU processes" }
  - { slug: cpu-temperature-elim, title: "Report CPU temperature to LSF with an elim" }
  - { slug: filesystem-mounted-elim, title: "Report missing filesystem mounts to LSF with an elim" }
  - { slug: flexlm-license-elim, title: "Report free FlexLM license seats to LSF with an elim" }
---
{% raw %}
## What it does

- Exits with ELIM_ABORT_VALUE on hosts where neither resource is expected or nvidia-smi is missing.
- Every INTERVAL seconds queries temperature and uncorrected ECC count for each GPU.
- Reports the maximum temperature as gpu_maxtemp and the summed error count as gpu_ecc.

## The script

[Download gpu-health-elim.sh](/assets/lsf-scripts/gpu-health-elim.sh){: .download-link} 49 lines, Bash.

```bash
#!/bin/bash
# gpu-health-elim.sh - Report GPU temperature and ECC errors to LSF with an elim
#
# GPU faults usually show as rising temperatures or ECC counts before jobs
# begin to fail. Publishing both as load indices lets you see them in lsload,
# select against them in queues and alert on them.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Names of the two resources, in this order, as defined in lsf.shared.
RESOURCES="gpu_maxtemp gpu_ecc"
# nvidia-smi command.
NVIDIA_SMI="nvidia-smi"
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

command -v "$NVIDIA_SMI" > /dev/null 2>&1 || exit "${ELIM_ABORT_VALUE:-97}"
# shellcheck disable=SC2086
set -- $RESOURCES
temp_name=$1
ecc_name=$2
while :; do
    values=$("$NVIDIA_SMI" --query-gpu=temperature.gpu,ecc.errors.uncorrected.volatile.total \
        --format=csv,noheader,nounits 2>/dev/null |
        awk -F', *' '$1 ~ /^[0-9]+$/ { if ($1 > t) t = $1 }
                     $2 ~ /^[0-9]+$/ { e += $2 }
                     END { printf "%d %d", t, e }')
    # shellcheck disable=SC2086
    set -- ${values:-0 0}
    report="2 $temp_name ${1:-0} $ecc_name ${2:-0}"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESOURCES` | `gpu_maxtemp gpu_ecc` | Names of the two resources, in this order, as defined in lsf.shared. |
| `NVIDIA_SMI` | `nvidia-smi` | nvidia-smi command. |
| `INTERVAL` | `60` | Seconds between reports (not less than 15). |

## Install

```
cp gpu-health-elim.sh $LSF_SERVERDIR/elim.gpuhealth
chmod 755 $LSF_SERVERDIR/elim.gpuhealth
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  gpu_maxtemp   Numeric  60        Y           (Hottest GPU in C)
  gpu_ecc       Numeric  60        Y           (Uncorrected GPU ECC errors)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  gpu_maxtemp   [default]
  gpu_ecc       [default]
lsadmin reconfig
badmin mbdrestart
# keep jobs off hosts with GPU memory errors, in the GPU queue's lsb.queues entry:
#   RES_REQ = select[gpu_ecc==0]
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

## Things to know

- Recent LSF 10.1 fix packs can collect GPU metrics themselves; check what lsload already shows on your cluster before adding an elim for the same data.
- The nvidia-smi query fields were not re-checked against NVIDIA documentation for this collection.

{% endraw %}
