---
layout: resource
title: "LSF: External load indices (elim)"
seo_title: "LSF external load indices (elim): 9 scripts"
description: "elim scripts that report site-defined dynamic resources to LIM for scheduling and host selection. 9 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/load-indices/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "elim scripts that report site-defined dynamic resources to LIM for scheduling and host selection."
no_contact: true
---
9 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Report free local scratch space to LSF with an elim](/lsf-scripts/scratch-free-space-elim/) The built-in tmp index covers /tmp only.
- [Report GPU temperature and ECC errors to LSF with an elim](/lsf-scripts/gpu-health-elim/) GPU faults usually show as rising temperatures or ECC counts before jobs begin to fail.
- [Report missing filesystem mounts to LSF with an elim](/lsf-scripts/filesystem-mounted-elim/) A host that loses a shared filesystem keeps accepting jobs and fails them all.
- [Report InfiniBand link state to LSF with an elim](/lsf-scripts/infiniband-link-elim/) A host with a dead fabric port runs serial jobs normally but hangs every MPI job that includes it.
- [Report memory error counts to LSF with an elim](/lsf-scripts/memory-errors-elim/) A failing DIMM first shows as a rising count of corrected errors and then as uncorrected ones that crash jobs or corrupt results.
- [Report shared filesystem latency to LSF with an elim](/lsf-scripts/filesystem-latency-elim/) A mount can be present and still unusably slow from one host, because of a bad link or a stuck client.
- [Report each host's clock offset to LSF with an elim](/lsf-scripts/clock-offset-elim/) Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes build tools rebuild everything.
- [Report recent OOM kills per host to LSF with an elim](/lsf-scripts/oom-kill-count-elim/) When the kernel OOM killer fires, jobs die with a bare exit code and users assume the host crashed.
- [Report CPU temperature to LSF with an elim](/lsf-scripts/cpu-temperature-elim/) A failed fan or a blocked air path shows as one host running far hotter than its neighbours before it throttles or shuts down.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
