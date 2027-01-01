---
layout: script
title: "Report shared filesystem latency to LSF with an elim"
seo_title: "Report shared filesystem latency to LSF with an elim"
description: "LSF elim that times a small metadata operation on a shared filesystem from each host and reports the latency in milliseconds as an external load index."
summary: "A mount can be present and still unusably slow from one host, because of a bad link or a stuck client. Timing a real operation from each host exposes that, and the index can steer I/O-heavy jobs away."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: load-indices
category_title: "External load indices (elim)"
kind_label: "LSF elim"
code_language: bash
filename: "filesystem-latency-elim.sh"
download: /assets/lsf-scripts/filesystem-latency-elim.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf filesystem latency elim", "lsf slow nfs host detect", "lsf lustre latency load index", "lsf io aware host selection"]
related:
  - { slug: filesystem-mounted-elim, title: "Report missing filesystem mounts to LSF with an elim" }
  - { slug: scratch-free-space-elim, title: "Report free local scratch space to LSF with an elim" }
  - { slug: check-filesystems-pre-exec, title: "Check required filesystems in an LSF pre-exec" }
  - { slug: clock-offset-elim, title: "Report each host's clock offset to LSF with an elim" }
  - { slug: flexlm-license-elim, title: "Report free FlexLM license seats to LSF with an elim" }
---
{% raw %}
## What it does

- Exits with ELIM_ABORT_VALUE where the resource is not expected.
- Every INTERVAL seconds times a stat of PROBE_PATH under a timeout.
- Reports the elapsed milliseconds as fs_lat_ms, or TIMEOUT_MS when the operation did not finish.

## The script

[Download filesystem-latency-elim.sh](/assets/lsf-scripts/filesystem-latency-elim.sh){: .download-link} 48 lines, Bash.

```bash
#!/bin/bash
# filesystem-latency-elim.sh - Report shared filesystem latency to LSF with an elim
#
# A mount can be present and still unusably slow from one host, because of a
# bad link or a stuck client. Timing a real operation from each host exposes
# that, and the index can steer I/O-heavy jobs away.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="fs_lat_ms"
# Directory on the filesystem to probe.
PROBE_PATH="/scratch"
# Seconds before the probe is abandoned.
TIMEOUT_S=10
# Value reported when the probe times out or fails.
TIMEOUT_MS=99999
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
    start=$(date +%s%N)
    if timeout "$TIMEOUT_S" stat "$PROBE_PATH" > /dev/null 2>&1; then
        end=$(date +%s%N)
        latency=$(( (end - start) / 1000000 ))
    else
        latency=$TIMEOUT_MS
    fi
    report="1 $RESOURCES $latency"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESOURCES` | `fs_lat_ms` | Name of the resource, as defined in lsf.shared. |
| `PROBE_PATH` | `/scratch` | Directory on the filesystem to probe. |
| `TIMEOUT_S` | `10` | Seconds before the probe is abandoned. |
| `TIMEOUT_MS` | `99999` | Value reported when the probe times out or fails. |
| `INTERVAL` | `60` | Seconds between reports (not less than 15). |

## Install

```
cp filesystem-latency-elim.sh $LSF_SERVERDIR/elim.fslat
chmod 755 $LSF_SERVERDIR/elim.fslat
# lsf.shared, inside Begin Resource ... End Resource:
# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION
  fs_lat_ms     Numeric  60        Y           (Latency of a stat on the shared filesystem in ms)
# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:
# RESOURCENAME  LOCATION
  fs_lat_ms     [default]
lsadmin reconfig
badmin mbdrestart
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with external commands stubbed on PATH, checking the first load update line for the 'count name value' format.

## Things to know

- A stat of a directory is usually answered from the client cache after the first call, so this mostly detects hung or very slow mounts. Probe a file that another host rewrites if you need to see server latency.
- Uses GNU date for nanosecond timestamps.

{% endraw %}
