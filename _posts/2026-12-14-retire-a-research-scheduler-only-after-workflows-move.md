---
layout: post
title: "Retire a research scheduler only after workflows move"
seo_title: "LSF to Slurm Migration: Verify Workflows Before Retirement"
description: "Wirewalk Analysis proposes acceptance tests for academic HPC scheduler migrations, covering GPU placement, job dependencies, accounting and restart."
summary: "Use completed workflows and preserved policy as the acceptance criteria for retiring a scheduler."
date: "2026-12-14T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/retire-a-research-scheduler-only-after-workflows-move/
tags: [HPC, Slurm, GPU Clusters]
---

**Opinion.** Set a scheduler retirement date, then require evidence that representative workflows can finish under the new scheduler with their resource guarantees intact. A submission script that starts on the new cluster proves only the first step.

[NC State’s Hazel transition page](https://hpc.ncsu.edu/RunningJobs/Status.php), [covered in Wirewalk Signal](/signal/2026-12-14/#hpc-ai-news-nc-state-targets-lsf-retirement-on-hazel), describes moving compute nodes in batches after Slurm entered production in August. Each node serves one scheduler at a time. The university’s written schedule lists December 14 for retiring LSF. The timeline image still shows December 16–17. That discrepancy is a reminder to anchor a cutover to live scheduler state and a written decision from the operations team.

## Test the workflow from submission through restart

Select traces from actual work with the owners’ help. Include a GPU job with device and CPU binding, a multi-node MPI job, a large array with dependencies, and a long job that must resume from a checkpoint. Begin each run at its real entry point, including a workflow portal or submission wrapper where applicable. Compare allocation shape, data visibility, completion status, ledger records and recovery behavior. Capture elapsed time across the job chain. An unchanged kernel time can coexist with a longer wait or a broken handoff to the next stage.

Map queue limits, reservations, fair share and preemption into the new scheduler’s policy model. Test both admission and rejection with representative project entitlements. When a migration changes which nodes a workload can reach, validate PCIe or network locality and accelerator type under load. Publish those eligibility rules alongside the translated commands.

## Keep a record of what remains on the old system

During parallel operation, keep separate inventory for nodes, running jobs, pending jobs and reservations. Confirm every exception has an owner and a destination. Before decommissioning, preserve accounting exports and demonstrate that one representative interrupted workflow can restart on the new system. Keep recovery steps tied to the current state of the fleet, including how to drain a failed migration batch and reopen it safely.

Make workflow acceptance the final milestone. It gives administrators and research groups a shared answer to the cutover question: which jobs can run, under what policy, and with what recovery path?
