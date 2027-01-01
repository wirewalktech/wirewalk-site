---
layout: script
title: "Report CPU temperature to LSF with an elim"
seo_title: "Report CPU temperature to LSF with an elim"
description: "LSF elim that reads the hottest CPU package temperature from hwmon sysfs files on each host and reports it in degrees Celsius as a load index."
summary: "A failed fan or a blocked air path shows as one host running far hotter than its neighbours before it throttles or shuts down. Publishing CPU temperature as a load index makes such hosts stand out in lsload."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: load-indices
category_title: "External load indices (elim)"
kind_label: "LSF elim"
code_language: bash
filename: "cpu-temperature-elim.sh"
download: /assets/lsf-scripts/cpu-temperature-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf cpu temperature elim", "lsf host overheating detect", "lsf hwmon load index", "lsf thermal monitoring"]
related:
  - { slug: gpu-health-elim, title: "Report GPU temperature and ECC errors to LSF with an elim" }
  - { slug: node-power-elim, title: "Report host power draw to LSF with an elim" }
  - { slug: oom-kill-count-elim, title: "Report recent OOM kills per host to LSF with an elim" }
  - { slug: scratch-free-space-elim, title: "Report free local scratch space to LSF with an elim" }
  - { slug: flexlm-license-elim, title: "Report free FlexLM license seats to LSF with an elim" }
---
{% raw %}
## What it does

- Exits with ELIM_ABORT_VALUE where the resource is not expected or no temperature sensors are found.
- Every INTERVAL seconds reads every file matched by TEMP_GLOB, which hold millidegrees.
- Reports the highest value, in whole degrees, as cpu_temp.

## The script

[Download cpu-temperature-elim.sh](/assets/lsf-scripts/cpu-temperature-elim.sh){: .download-link} 44 lines, Bash.

```bash
#!/bin/bash
# cpu-temperature-elim.sh - Report CPU temperature to LSF with an elim
#
# A failed fan or a blocked air path shows as one host running far hotter than
# its neighbours before it throttles or shuts down. Publishing CPU temperature
# as a load index makes such hosts stand out in lsload.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="cpu_temp"
# sysfs temperature files in millidegrees Celsius.
TEMP_GLOB="/sys/class/hwmon/hwmon*/temp*_input"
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

hottest() {
    # shellcheck disable=SC2086
    cat $TEMP_GLOB 2>/dev/null | awk '$1 ~ /^[0-9]+$/ { if ($1 > m) m = $1; n++ }
                                      END { if (!n) exit 1; printf "%d", m / 1000 }'
}
hottest > /dev/null || exit "${ELIM_ABORT_VALUE:-97}"
while :; do
    temp=$(hottest) || temp=0
    report="1 $RESOURCES $temp"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESOURCES` | `cpu_temp` | Name of the resource, as defined in lsf.shared. |
| `TEMP_GLOB` | `/sys/class/hwmon/hwmon*/temp*_input` | sysfs temperature files in millidegrees Celsius. |
| `INTERVAL` | `60` | Seconds between reports (not less than 15). |

## Install

```
cp cpu-temperature-elim.sh $LSF_SERVERDIR/elim.cputemp
chmod 755 $LSF_SERVERDIR/elim.cputemp
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  cpu_temp      Numeric  60        Y           (Hottest CPU sensor in C)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  cpu_temp      [default]
lsadmin reconfig
badmin mbdrestart
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

## Things to know

- hwmon also exposes board, NVMe and other sensors. Narrow TEMP_GLOB to the coretemp or k10temp device on your hardware if you want CPU packages only.

{% endraw %}
