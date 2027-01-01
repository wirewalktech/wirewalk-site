---
layout: script
title: "Report free FlexLM license seats to LSF with an elim"
seo_title: "Report free FlexLM license seats to LSF with an elim"
description: "LSF elim that runs lmstat for a list of FlexLM features on the management host and reports free seats for each as shared external load indices."
summary: "Jobs that reserve a license resource only wait correctly if LSF knows how many seats are free. This elim asks the license server on a schedule and reports the free seats per feature as shared resources."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: licenses
category_title: "Licenses"
kind_label: "LSF elim"
code_language: bash
filename: "flexlm-license-elim.sh"
download: /assets/lsf-scripts/flexlm-license-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf flexlm elim", "lsf license resource elim", "lsf lmstat shared resource", "lsf rusage license"]
related:
  - { slug: require-license-rusage, title: "Add missing license reservations to LSF jobs" }
  - { slug: check-elim-output, title: "Validate the output of an LSF elim before installing it" }
  - { slug: scratch-free-space-elim, title: "Report free local scratch space to LSF with an elim" }
  - { slug: gpu-health-elim, title: "Report GPU temperature and ECC errors to LSF with an elim" }
---
{% raw %}
## What it does

- Runs only on the management host (LSF_MASTER is Y); exits with ELIM_ABORT_VALUE elsewhere.
- For each resource:feature pair runs lmutil lmstat once and parses the issued and in-use totals.
- Reports free seats for every resource in one update line; a failed query reports 0 for that feature.

## The script

[Download flexlm-license-elim.sh](/assets/lsf-scripts/flexlm-license-elim.sh){: .download-link} 45 lines, Bash.

```bash
#!/bin/bash
# flexlm-license-elim.sh - Report free FlexLM license seats to LSF with an elim
#
# Jobs that reserve a license resource only wait correctly if LSF knows how
# many seats are free. This elim asks the license server on a schedule and
# reports the free seats per feature as shared resources.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated resource:feature pairs. The resource names must be defined
# in lsf.shared.
FEATURES="lic_fluent:fluent lic_abaqus:abaqus"
# Path to lmutil.
LMUTIL="/opt/flexlm/bin/lmutil"
# port@host of the license server.
LICENSE_SERVER="27000@licserver"
# Seconds between reports (not less than 15).
INTERVAL=60
# ------------------------------------------------------------ END CONFIG

# Shared license counts are reported once for the cluster, from the
# management host.
if [ "${LSF_MASTER:-Y}" != "Y" ]; then
    exit "${ELIM_ABORT_VALUE:-97}"
fi
while :; do
    report=""
    count=0
    for pair in $FEATURES; do
        resource=${pair%%:*}
        feature=${pair#*:}
        free=$("$LMUTIL" lmstat -c "$LICENSE_SERVER" -f "$feature" 2>/dev/null |
            sed -n "s/^Users of $feature: *(Total of \\([0-9]*\\) licenses\\{0,1\\} issued; *Total of \\([0-9]*\\) licenses\\{0,1\\} in use).*/\\1 \\2/p" |
            awk 'NR == 1 { f = $1 - $2; if (f < 0) f = 0; print f }')
        report="$report $resource ${free:-0}"
        count=$((count + 1))
    done
    report="$count$report"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `FEATURES` | `lic_fluent:fluent lic_abaqus:abaqus` | Space-separated resource:feature pairs. The resource names must be defined in lsf.shared. |
| `LMUTIL` | `/opt/flexlm/bin/lmutil` | Path to lmutil. |
| `LICENSE_SERVER` | `27000@licserver` | port@host of the license server. |
| `INTERVAL` | `60` | Seconds between reports (not less than 15). |

## Install

```
cp flexlm-license-elim.sh $LSF_SERVERDIR/elim.flexlm
chmod 755 $LSF_SERVERDIR/elim.flexlm
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  lic_fluent    Numeric  60        N           (Free fluent seats)
  lic_abaqus    Numeric  60        N           (Free abaqus seats)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  lic_fluent    [all]
  lic_abaqus    [all]
lsadmin reconfig
badmin mbdrestart
# jobs then reserve a seat:  bsub -R "rusage[lic_fluent=1]" ...
# check:  lsinfo lists the resources once LIM has been reconfigured
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

## Things to know

- Seats taken outside LSF between two reports are not seen until the next report, so a job can occasionally start without a license. Adding a duration to rusage shortens that window.
- IBM's License Scheduler product does this with real allocation rules; the elim is the simple alternative.

{% endraw %}
