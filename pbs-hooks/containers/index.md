---
layout: resource
title: "PBS: Containers"
seo_title: "PBS containers: 3 scripts"
description: "Hooks that validate container image requests and clean up after containerized jobs. 3 tested PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/containers/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Hooks that validate container image requests and clean up after containerized jobs."
no_contact: true
---
3 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS queuejob hook

- [Restrict PBS container jobs to approved registries](/pbs-hooks/validate-container-image/) Container jobs that pull arbitrary images from the internet, or pass options such as --privileged, bypass the controls on the rest of the software stack.

## PBS execjob_begin hook

- [Check the container image exists before a PBS job starts](/pbs-hooks/check-container-image-on-node/) A container job whose image path has a typo, or sits on a filesystem the compute nodes do not mount, waits in the queue and then fails in its first second with an obscure runtime error.

## PBS execjob_end hook

- [Remove containers a PBS job left running](/pbs-hooks/remove-leftover-containers/) Containers started through a daemon-based runtime are children of the daemon, not of the job, so they keep running after PBS has cleaned up the job's own processes.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
