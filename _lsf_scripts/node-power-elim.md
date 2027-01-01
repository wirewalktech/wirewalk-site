---
layout: script
title: "Report host power draw to LSF with an elim"
seo_title: "Report host power draw to LSF with an elim"
description: "LSF elim that derives average CPU package power in watts from RAPL energy counters between reports and publishes it as an external load index."
summary: "To manage a power budget you first need to see power next to the scheduler's view of each host. This elim turns the RAPL energy counters into watts and reports them where lsload and resource requirements can use them."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: energy-power
category_title: "Energy and power"
kind_label: "LSF elim"
code_language: bash
filename: "node-power-elim.sh"
download: /assets/lsf-scripts/node-power-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf power draw elim", "lsf rapl watts load index", "lsf power monitoring", "lsf energy aware scheduling elim"]
related:
  - { slug: record-job-energy, title: "Record CPU energy per LSF job with RAPL counters" }
  - { slug: set-cpu-governor-pre-post, title: "Switch the CPU governor around exclusive LSF jobs" }
  - { slug: cpu-temperature-elim, title: "Report CPU temperature to LSF with an elim" }
  - { slug: clock-offset-elim, title: "Report each host's clock offset to LSF with an elim" }
---
{% raw %}
## What it does

- Exits with ELIM_ABORT_VALUE where the resource is not expected or the host has no RAPL counters.
- Every INTERVAL seconds sums the package energy counters and divides the increase by the elapsed time.
- Reports the result as power_w; a counter wrap repeats the previous value instead of a negative number.

## The script

[Download node-power-elim.sh](/assets/lsf-scripts/node-power-elim.sh){: .download-link} 52 lines, Bash.

```bash
#!/bin/bash
# node-power-elim.sh - Report host power draw to LSF with an elim
#
# To manage a power budget you first need to see power next to the scheduler's
# view of each host. This elim turns the RAPL energy counters into watts and
# reports them where lsload and resource requirements can use them.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="power_w"
# Package energy counters in microjoules.
RAPL_GLOB="/sys/class/powercap/intel-rapl:[0-9]*/energy_uj"
# Seconds between reports (not less than 15).
INTERVAL=30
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

energy_uj() {
    # shellcheck disable=SC2086
    cat $RAPL_GLOB 2>/dev/null | awk '$1 ~ /^[0-9]+$/ { s += $1; n++ }
                                      END { if (!n) exit 1; printf "%.0f", s }'
}
last_e=$(energy_uj) || exit "${ELIM_ABORT_VALUE:-97}"
last_t=$(date +%s)
watts=0
while :; do
    now_e=$(energy_uj) || now_e=$last_e
    now_t=$(date +%s)
    if [ "$now_t" -gt "$last_t" ] && [ "$now_e" -ge "$last_e" ]; then
        watts=$(( (now_e - last_e) / 1000000 / (now_t - last_t) ))
    fi
    last_e=$now_e
    last_t=$now_t
    report="1 $RESOURCES $watts"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESOURCES` | `power_w` | Name of the resource, as defined in lsf.shared. |
| `RAPL_GLOB` | `/sys/class/powercap/intel-rapl:[0-9]*/energy_uj` | Package energy counters in microjoules. |
| `INTERVAL` | `30` | Seconds between reports (not less than 15). |

## Install

```
cp node-power-elim.sh $LSF_SERVERDIR/elim.power
chmod 755 $LSF_SERVERDIR/elim.power
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  power_w       Numeric  30        Y           (CPU package power in W)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  power_w       [default]
lsadmin reconfig
badmin mbdrestart
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

## Things to know

- This is CPU package power, not whole-host power. For the latter read the BMC and report that value instead.
- energy_uj is readable only by root on recent kernels; an elim is started by LIM, which normally runs as root.
- Only the first report (0 W, before a second sample exists) is covered by the tests.

{% endraw %}
