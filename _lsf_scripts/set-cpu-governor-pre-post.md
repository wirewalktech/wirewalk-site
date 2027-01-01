---
layout: script
title: "Switch the CPU governor around exclusive LSF jobs"
seo_title: "Switch the CPU governor around exclusive LSF jobs"
description: "LSF host-based pre-exec and post-exec script that sets the cpufreq governor to performance while an exclusive job runs and to a power-saving one after."
summary: "Idle hosts waste power under the performance governor, and busy hosts lose speed under a power-saving one. Tying the governor to job start and end gives full speed for jobs and lower draw between them."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: energy-power
category_title: "Energy and power"
kind_label: "LSF host pre-exec and post-exec"
code_language: bash
filename: "set-cpu-governor-pre-post.sh"
download: /assets/lsf-scripts/set-cpu-governor-pre-post.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf cpu governor", "lsf power saving idle hosts", "lsf cpufreq pre-exec", "lsf performance governor jobs"]
related:
  - { slug: record-job-energy, title: "Record CPU energy per LSF job with RAPL counters" }
  - { slug: node-power-elim, title: "Report host power draw to LSF with an elim" }
  - { slug: drop-page-cache-post-exec, title: "Drop the page cache after exclusive LSF jobs" }
  - { slug: block-exclusive-jobs, title: "Block bsub -x exclusive jobs outside chosen LSF queues" }
---
{% raw %}
## What it does

- Called with 'begin' from HOST_PRE_EXEC, writes BUSY_GOVERNOR to every CPU's scaling_governor file.
- Called with 'end' from HOST_POST_EXEC, writes IDLE_GOVERNOR back.
- Acts only for queues in EXCLUSIVE_QUEUES and never fails the job.

## The script

[Download set-cpu-governor-pre-post.sh](/assets/lsf-scripts/set-cpu-governor-pre-post.sh){: .download-link} 34 lines, Bash.

```bash
#!/bin/bash
# set-cpu-governor-pre-post.sh - Switch the CPU governor around exclusive LSF jobs
#
# Idle hosts waste power under the performance governor, and busy hosts lose
# speed under a power-saving one. Tying the governor to job start and end
# gives full speed for jobs and lower draw between them.
#
# Kind: LSF host pre-exec and post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues whose jobs have hosts to themselves.
EXCLUSIVE_QUEUES="wholehost benchmark"
# Governor while a job runs.
BUSY_GOVERNOR="performance"
# Governor when the host is idle.
IDLE_GOVERNOR="powersave"
# sysfs files to write.
GOVERNOR_GLOB="/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor"
# ------------------------------------------------------------ END CONFIG

[ -n "${LSB_QUEUE:-}" ] || exit 0
case " $EXCLUSIVE_QUEUES " in *" $LSB_QUEUE "*) ;; *) exit 0 ;; esac
case "${1:-}" in
    begin) governor=$BUSY_GOVERNOR ;;
    end)   governor=$IDLE_GOVERNOR ;;
    *)     echo "usage: $0 begin|end" >&2; exit 0 ;;
esac
# shellcheck disable=SC2086
for f in $GOVERNOR_GLOB; do
    [ -w "$f" ] && echo "$governor" > "$f" 2>/dev/null
done
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `EXCLUSIVE_QUEUES` | `wholehost benchmark` | Space-separated queues whose jobs have hosts to themselves. |
| `BUSY_GOVERNOR` | `performance` | Governor while a job runs. |
| `IDLE_GOVERNOR` | `powersave` | Governor when the host is idle. |
| `GOVERNOR_GLOB` | `/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor` | sysfs files to write. |

## Install

```
cp set-cpu-governor-pre-post.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/set-cpu-governor-pre-post.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
HOST_PRE_EXEC  = /shared/lsf/scripts/set-cpu-governor-pre-post.sh begin
HOST_POST_EXEC = /shared/lsf/scripts/set-cpu-governor-pre-post.sh end
badmin reconfig
# lsf.sudoers: writing the governor needs root
LSB_PRE_POST_EXEC_USER=root
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- Governor names depend on the cpufreq driver: intel_pstate offers performance and powersave only.
- LSF has its own energy-aware scheduling features for CPU frequency; use those if you are licensed for them rather than this script.

{% endraw %}
