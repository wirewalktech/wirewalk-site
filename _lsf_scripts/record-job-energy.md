---
layout: script
title: "Record CPU energy per LSF job with RAPL counters"
seo_title: "Record CPU energy per LSF job with RAPL counters"
description: "LSF host-based pre-exec and post-exec script that reads RAPL package energy counters at job start and end and logs the joules each host spent on the job."
summary: "Energy per job is the basis for efficiency reports and energy-aware charging, and on Intel and AMD hosts the CPU packages already count it. This script takes the counter difference over the job's life on each host."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: energy-power
category_title: "Energy and power"
kind_label: "LSF host pre-exec and post-exec"
code_language: bash
filename: "record-job-energy.sh"
download: /assets/lsf-scripts/record-job-energy.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf job energy consumption", "lsf rapl pre-exec", "lsf energy accounting per job", "lsf HOST_PRE_EXEC HOST_POST_EXEC example"]
related:
  - { slug: node-power-elim, title: "Report host power draw to LSF with an elim" }
  - { slug: set-cpu-governor-pre-post, title: "Switch the CPU governor around exclusive LSF jobs" }
  - { slug: write-job-end-record, title: "Write a JSON record when each LSF job ends" }
---
{% raw %}
## What it does

- Called with 'begin' from HOST_PRE_EXEC, it stores the sum of the package counters in a per-job state file.
- Called with 'end' from HOST_POST_EXEC, it reads the counters again and subtracts, correcting one counter wrap.
- Logs job ID, host and joules to syslog and removes the state file.

## The script

[Download record-job-energy.sh](/assets/lsf-scripts/record-job-energy.sh){: .download-link} 68 lines, Bash.

```bash
#!/bin/bash
# record-job-energy.sh - Record CPU energy per LSF job with RAPL counters
#
# Energy per job is the basis for efficiency reports and energy-aware
# charging, and on Intel and AMD hosts the CPU packages already count it. This
# script takes the counter difference over the job's life on each host.
#
# Kind: LSF host pre-exec and post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Package energy counters in microjoules.
RAPL_GLOB="/sys/class/powercap/intel-rapl:[0-9]*/energy_uj"
# Counter ranges, used to correct wrap-around.
RAPL_MAX_GLOB="/sys/class/powercap/intel-rapl:[0-9]*/max_energy_range_uj"
# Per-host directory for start readings.
STATE_DIR="/var/tmp/lsf_energy"
# syslog tag.
TAG="lsf-energy"
# logger command.
LOGGER="logger"
# ------------------------------------------------------------ END CONFIG

# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi

sum_files() {
    total=0
    found=0
    # shellcheck disable=SC2086
    for f in $1; do
        [ -r "$f" ] || continue
        v=$(cat "$f" 2>/dev/null)
        case "$v" in ''|*[!0-9]*) continue ;; esac
        total=$((total + v))
        found=1
    done
    [ "$found" = 1 ] && echo "$total"
}
now=$(sum_files "$RAPL_GLOB")
[ -n "$now" ] || exit 0          # no RAPL on this host
state="$STATE_DIR/$job_tag"
case "${1:-}" in
    begin)
        mkdir -p "$STATE_DIR" 2>/dev/null
        echo "$now" > "$state" 2>/dev/null
        ;;
    end)
        start=$(cat "$state" 2>/dev/null)
        rm -f -- "$state"
        case "$start" in ''|*[!0-9]*) exit 0 ;; esac
        delta=$((now - start))
        if [ "$delta" -lt 0 ]; then
            span=$(sum_files "$RAPL_MAX_GLOB")
            delta=$((delta + ${span:-0}))
        fi
        "$LOGGER" -t "$TAG" -- "job=$job_tag host=$(hostname) user=$(id -un) joules=$((delta / 1000000))" 2>/dev/null
        ;;
    *)
        echo "usage: $0 begin|end" >&2
        exit 0
        ;;
esac
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RAPL_GLOB` | `/sys/class/powercap/intel-rapl:[0-9]*/energy_uj` | Package energy counters in microjoules. |
| `RAPL_MAX_GLOB` | `/sys/class/powercap/intel-rapl:[0-9]*/max_energy_range_uj` | Counter ranges, used to correct wrap-around. |
| `STATE_DIR` | `/var/tmp/lsf_energy` | Per-host directory for start readings. |
| `TAG` | `lsf-energy` | syslog tag. |
| `LOGGER` | `logger` | logger command. |

## Install

```
cp record-job-energy.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/record-job-energy.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
HOST_PRE_EXEC  = /shared/lsf/scripts/record-job-energy.sh begin
HOST_POST_EXEC = /shared/lsf/scripts/record-job-energy.sh end
badmin reconfig
# energy_uj is readable only by root on recent kernels; then also set in lsf.sudoers:
LSB_PRE_POST_EXEC_USER=root
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- RAPL covers CPU packages (and DRAM on some servers), not GPUs, fans or power supply losses; treat the figure as a lower bound.
- On hosts shared between jobs the whole host's energy is attributed to each job that ran there. Use it for exclusive queues.
- A counter that wraps more than once during a very long job is undercounted.

{% endraw %}
