---
layout: script
title: "Report free local scratch space to LSF with an elim"
seo_title: "Report free local scratch space to LSF with an elim"
description: "LSF elim that reports free megabytes on each host's local scratch filesystem as an external load index, so jobs can select hosts with enough space."
summary: "The built-in tmp index covers /tmp only. Sites with a separate local scratch filesystem need their own index so that jobs can ask for hosts with space, and hosts full of leftovers stop receiving work."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: load-indices
category_title: "External load indices (elim)"
kind_label: "LSF elim"
code_language: bash
filename: "scratch-free-space-elim.sh"
download: /assets/lsf-scripts/scratch-free-space-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf elim example", "lsf external load index disk space", "lsf scratch space resource", "lsf elim bash script"]
related:
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory in an LSF pre-exec" }
  - { slug: filesystem-mounted-elim, title: "Report missing filesystem mounts to LSF with an elim" }
  - { slug: check-elim-output, title: "Validate the output of an LSF elim before installing it" }
  - { slug: gpu-health-elim, title: "Report GPU temperature and ECC errors to LSF with an elim" }
  - { slug: flexlm-license-elim, title: "Report free FlexLM license seats to LSF with an elim" }
---
{% raw %}
## What it does

- Checks LSF_RESOURCES and exits with ELIM_ABORT_VALUE on hosts where the resource is not expected.
- Every INTERVAL seconds reads the free space of SCRATCH_PATH with df.
- Writes '1 scratch_free VALUE' to standard output for LIM.

## The script

[Download scratch-free-space-elim.sh](/assets/lsf-scripts/scratch-free-space-elim.sh){: .download-link} 39 lines, Bash.

```bash
#!/bin/bash
# scratch-free-space-elim.sh - Report free local scratch space to LSF with an elim
#
# The built-in tmp index covers /tmp only. Sites with a separate local scratch
# filesystem need their own index so that jobs can ask for hosts with space,
# and hosts full of leftovers stop receiving work.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="scratch_free"
# Filesystem to measure.
SCRATCH_PATH="/scratch/local"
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
    free_mb=$(df -Pm "$SCRATCH_PATH" 2>/dev/null | awk 'NR == 2 { print $4 }')
    case "$free_mb" in ''|*[!0-9]*) free_mb=0 ;; esac
    report="1 $RESOURCES $free_mb"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESOURCES` | `scratch_free` | Name of the resource, as defined in lsf.shared. |
| `SCRATCH_PATH` | `/scratch/local` | Filesystem to measure. |
| `INTERVAL` | `60` | Seconds between reports (not less than 15). |

## Install

```
cp scratch-free-space-elim.sh $LSF_SERVERDIR/elim.scratch
chmod 755 $LSF_SERVERDIR/elim.scratch
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  scratch_free  Numeric  60        N           (Free local scratch in MB)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  scratch_free  [default]
lsadmin reconfig
badmin mbdrestart
# use it:  bsub -R "select[scratch_free>20000] rusage[scratch_free=20000]" ...
# check:   lsinfo lists the resource; lsload shows its value after about a minute
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

## Things to know

- The index is a measurement, not a reservation, unless jobs also put it in rusage; then LSF subtracts reserved amounts between reports.
- An elim runs on every host where its resources are mapped; keep the loop cheap.

{% endraw %}
