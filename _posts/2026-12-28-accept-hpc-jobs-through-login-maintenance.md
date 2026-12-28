---
layout: post
title: "Require HPC jobs to survive login maintenance"
seo_title: "HPC Login-Node Maintenance: Batch and Data Recovery Tests"
description: "Wirewalk Analysis proposes acceptance tests for batch progress, external dependencies, and checkpoint retrieval when HPC login services are unavailable."
summary: "An allocated job can depend on a frontend for authentication, input, or output. Commission each dependency while the frontend is deliberately unavailable in staging."
date: "2026-12-28T08:03:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/accept-hpc-jobs-through-login-maintenance/
tags: [HPC, Operations, Networking, Storage, Checkpointing, Procurement]
content_type: Opinion
domain: Cluster operations and commissioning
---

**Opinion.** Put login and gateway maintenance into HPC acceptance. Require a batch workload to keep producing valid work through a frontend outage, or to stop with a restartable checkpoint when an essential dependency goes away. A healthy allocation and a reachable parallel filesystem give only part of the answer. The acceptance test should follow the job from admission through validated output and exercise the user's way back to the data.

## What the maintenance notices establish

[Nagoya University's FLOW Type II notice](https://www.cc.nagoya-u.ac.jp/ja/news/2026/12/flow2-maintenance-20261223/) describes staggered work on login nodes, Open OnDemand and Nextcloud on December 25 and 28. It says running jobs are generally unaffected, with a consequential exception. A job that reaches an external network through the frontend may be interrupted or terminated. The statement is an operator warning. No count of affected jobs was published in that notice. See the [Nagoya item in Signal](/signal/2026-12-28/#hpc-ai-news-nagoya-warns-of-batch-job-egress-risk-during-frontend-maintenance).

[LUMI's service record](https://status.lumi.csc.fi/api/maintenance) gives a revised, tentative December 30 morning target for login access. The original operating plan kept already submitted work active and blocked internet from compute nodes. LUMI documents a [read-only file-transfer fallback](https://docs.lumi-supercomputer.eu/runjobs/lumi_env/fallback/) whose availability depends on the storage and network conditions. See the [LUMI item in Signal](/signal/2026-12-28/#hpc-ai-news-lumi-targets-december-30-login-reopening-after-access-delay).

[Jülich's service notice](https://status.jsc.fz-juelich.de/services/49/#incident-1523), covered in [last week's Signal](/signal/2026-12-21/#hpc-ai-news-jupiter-access-remains-suspended-pending-a-supplier-update), describes a different failure boundary. Jülich suspended JUPITER queue and login access and directed users to JUDAC for specific storage systems. That is evidence of an operator-provided alternate path for named data. It does not establish that every scratch namespace or checkpoint remained accessible. [NERSC's data transfer node documentation](https://docs.nersc.gov/systems/dtn/) supplies another example of a service with a defined storage access list.

## Specify what each workload needs during the outage

| Dependency | Evidence to request |
|---|---|
| Package, container, or model fetch | An approved pre-staged artifact, its immutable identity and a low-privilege staging run that starts without a frontend fetch. |
| Project identity and authorization | A session that starts, expires and renews under the documented access policy, with a separate check that revoked access stays revoked. |
| License or remote workflow endpoint | Endpoint reachability from the intended execution network, the application's behavior during a timeout, and an agreed restart or failure path. |
| Result and checkpoint publication | The expected write and commit sequence, a manifest of fully committed outputs, and a retrieval route with its actual storage and identity dependencies documented. |

A mirrored hostname or a second login node can share a firewall, proxy, identity provider, mount or route with the first. Ask the vendor to draw the dependency graph and name the service failure domain per step. A transfer node can protect retrieval from login service disruption only when it has the required namespace, permissions and a viable access path.

## Commission the maintenance case

In an isolated acceptance environment, establish a healthy baseline with the same scheduler policy, data layout, access rules, job size and credentials intended for the deployment. Use an expendable dataset and a checkpoint the application actually knows how to resume. Observe queue state and application progress separately.

Have the operator isolate the staging frontend or its documented gateway under an approved change. Run one job with inputs already staged and one job with a deliberate external dependency. Include a long enough hold for a scheduled output or credential renewal. Record the last known good step, committed output identity, time to the next valid result and any failed transfers. Confirm the dependent job fails clearly or resumes with the documented retry window. Restore the staged service through the approved rollback and check for duplicate outputs, stalled jobs and permission failures.

Next, retrieve the last committed checkpoint through the alternate route using a normal project account. Verify the full artifact set against its manifest and restore it in an eligible staging allocation. The [checkpoint portability guide](/writing/pytorch-reshard-checkpoint-portability/) explains why an apparently complete file set can still fail application restore. Count success only after the application resumes and reaches a verifiable next step.

Define the permissible loss of work and elapsed time to verified recovery before testing. Use the [maintenance acceptance worksheet](/assets/lab-tools/hpc-frontend-maintenance-acceptance.csv) to record observed results. The requirements will vary with the workload. An offline scientific solver with local input can have a stronger continuity target than an interactive workflow with a synchronous remote service. Make that difference explicit in the operating agreement and link the evidence to the [cluster acceptance guide](/guides/cluster-acceptance/).
