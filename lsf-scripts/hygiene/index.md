---
layout: resource
title: "LSF: Naming, paths and mail hygiene"
seo_title: "LSF naming, paths and mail hygiene: 5 scripts"
description: "esub scripts that keep job names, output paths, working directories and mail settings sane. 5 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/hygiene/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "esub scripts that keep job names, output paths, working directories and mail settings sane."
no_contact: true
---
5 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Enforce a naming pattern for LSF jobs](/lsf-scripts/sanitize-job-name/) Job names end up in output file names, in dependency expressions and in monitoring dashboards.
- [Reject LSF jobs whose output cannot be delivered](/lsf-scripts/restrict-output-paths/) A job submitted from /tmp on a login host, or with -o pointing there, runs to the end and then loses its output because that path is different on the execution host.
- [Restrict LSF job mail to approved domains](/lsf-scripts/restrict-mail-recipients/) bsub -u accepts any address, which turns a large job array with notifications into a way to flood an outside mailbox through your relay.
- [Refuse per-job mail on large LSF job arrays](/lsf-scripts/block-mail-on-large-arrays/) With -B or -N every element of a job array sends its own mail.
- [Stop LD_PRELOAD leaking from login sessions into LSF jobs](/lsf-scripts/clear-preload-variables/) bsub copies the whole login environment into the job.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
