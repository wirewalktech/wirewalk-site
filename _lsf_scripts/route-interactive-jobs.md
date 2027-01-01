---
layout: script
title: "Route interactive LSF jobs to the interactive queue"
seo_title: "Route interactive LSF jobs to the interactive queue"
description: "LSF esub that sends bsub -I, -Ip and -Is sessions to the interactive queue when no queue is named and rejects them in batch-only queues."
summary: "Interactive sessions need to start at once, which only works on a pool kept free for them. This esub steers interactive submissions to that queue and keeps them out of batch queues."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "LSF esub"
code_language: bash
filename: "route-interactive-jobs.sh"
download: /assets/lsf-scripts/route-interactive-jobs.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf interactive queue", "bsub -Is routing", "lsf INTERACTIVE=ONLY", "lsf esub interactive job"]
related:
  - { slug: cap-interactive-run-limit, title: "Cap and default the run limit of interactive LSF jobs" }
  - { slug: route-by-run-limit, title: "Route LSF jobs to short, normal or long queues by run limit" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route LSF jobs that request GPUs to the GPU queue" }
  - { slug: route-by-slot-count, title: "Route LSF jobs by slot count" }
  - { slug: cap-run-limit-by-queue, title: "Cap the LSF run limit per queue with a clear message" }
---
{% raw %}
## What it does

- Detects interactive submissions from LSB_SUB_INTERACTIVE.
- Sets the queue to INTERACTIVE_QUEUE when the user named none.
- Rejects interactive jobs in queues that are not on the allowed list.

## The script

[Download route-interactive-jobs.sh](/assets/lsf-scripts/route-interactive-jobs.sh){: .download-link} 53 lines, Bash.

```bash
#!/bin/bash
# route-interactive-jobs.sh - Route interactive LSF jobs to the interactive queue
#
# Interactive sessions need to start at once, which only works on a pool kept
# free for them. This esub steers interactive submissions to that queue and
# keeps them out of batch queues.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Queue for interactive sessions.
INTERACTIVE_QUEUE="interactive"
# Other queues that accept interactive jobs.
ALSO_ALLOWED="debug gpu_interactive"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}
# Reject the job. An esub that aborts must not write to the modify files.
reject() {
    echo "$*" >&2
    exit "${LSB_SUB_ABORT_VALUE:-97}"
}
# Change one bsub option for this job.
modify() {
    if printf '%s' "$2" | grep -Eq '^(Y|N|SUB_RESET|[0-9]+)$'; then
        echo "$1=$2" >> "$LSB_SUB_MODIFY_FILE"
    else
        echo "$1=\"$2\"" >> "$LSB_SUB_MODIFY_FILE"
    fi
}
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

[ "$(parm LSB_SUB_INTERACTIVE)" = "Y" ] || exit 0
queue=$(parm LSB_SUB_QUEUE)
if [ -z "$queue" ]; then
    modify LSB_SUB_QUEUE "$INTERACTIVE_QUEUE"
    exit 0
fi
[ "$queue" = "$INTERACTIVE_QUEUE" ] && exit 0
in_list "$ALSO_ALLOWED" "$queue" && exit 0
reject "Interactive jobs are not accepted in queue '$queue'. Use bsub -q $INTERACTIVE_QUEUE -Is ..."
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `INTERACTIVE_QUEUE` | `interactive` | Queue for interactive sessions. |
| `ALSO_ALLOWED` | `debug gpu_interactive` | Other queues that accept interactive jobs. |

## Install

```
cp route-interactive-jobs.sh $LSF_SERVERDIR/esub.iq
chmod 755 $LSF_SERVERDIR/esub.iq
# per job:        bsub -a iq ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="iq"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- INTERACTIVE=NO and INTERACTIVE=ONLY in lsb.queues enforce the same split on the server side; keep them set and use the esub for the automatic routing.

{% endraw %}
