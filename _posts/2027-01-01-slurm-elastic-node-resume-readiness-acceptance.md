---
layout: post
title: "Validate Slurm elastic-node resume readiness before admitting GPU jobs"
seo_title: "Slurm Elastic Node Resume: Timeout, Readiness and Acceptance Testing"
description: "Measure cold-node registration, accelerator and storage readiness separately from queue wait and configure Slurm recovery gates from measured evidence."
summary: "An acceptance procedure for elastic HPC and AI node provisioning that separates scheduler power-state transitions from real application readiness."
date: "2027-01-01T09:23:00-05:00"
category: Scheduling
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/slurm-elastic-node-resume-readiness-acceptance/
tags: [HPC, AI Infrastructure, Slurm, Cloud bursting, Reliability, Acceptance testing]
content_type: Technical guide
domain: Scheduling and orchestration
---

An elastic GPU partition can be a cost-saving design when idle nodes suspend and return when work arrives. It can also introduce a new failure mode: an allocation appears to be provisioning, but an incomplete boot leaves the job without the expected accelerator, fabric or mounted application data.

**Evidence and version boundary:** procedure based on SchedMD's published power-saving guide and CLI documentation for Slurm 26.11, as identified by the official documentation index checked January 1, 2027. The installed release must be recorded, and commands/settings verified against its matching documentation before executing this test. No scheduler provisioning measurements were made.

## Separate scheduler and application clocks

SchedMD documents the role of the configured `ResumeProgram`, and a deadline for node registration defined by `ResumeTimeout`. A node missing that deadline can be marked DOWN and the requested work requeued. The `ResumeRate` setting can limit how many nodes leave power-saving mode per minute; a value of zero is unlimited in the reviewed documentation.

| Event | Evidence to retain |
| --- | --- |
| Job becomes eligible | Scheduler job record and queue reason |
| Resume is requested | Controller log or approved event stream |
| Machine begins boot | Authoritative provisioning or BMC observation |
| Node registers | Controller record including boot identity |
| Application path is ready | Allocated diagnostic step checking device, network and storage |
| Job completes | Exit status and correctness result |

Queue wait is not boot time. A successful provisioning-hook exit is not evidence of a usable GPU. A registered daemon is not a successful application result. Measure and retain these times separately so that optimization addresses the actual bottleneck.

## Read-only preflight

Run the following official CLI queries only with an approved operator role on the intended lab partition. Select a test node and, after submitting the planned diagnostic work, its job ID. Do not post logs containing internal cloud metadata or node names publicly.

```bash
scontrol --version
scontrol show config | grep -E 'Resume|Suspend'
scontrol show node "$NODE"
scontrol show job "$JOB"
sacct -j "$JOB" --format=JobID,State,Submit,Start,End,ExitCode
```

Accounting fields need an enabled and working accounting path; a missing entry is not evidence of a job never starting. Compare the effective global configuration and applicable partition overrides, plus the node's power-save exclusions. Do not rely on the defaults from a tutorial. Check that the approved provisioner can reach its control service, the baseline boot image is pinned, and the intended registration and readiness checks are configured.

## Run warm, cold and burst tests

Use an isolated lab partition with cost and simultaneous-start limits approved in advance. Do not change state on production nodes or request billable cloud capacity as part of document validation.

1. Run the same small deterministic diagnostic on a healthy warm node. Record expected accelerator model or approved class, device count, relevant driver versions, fabric port identity and a small reference-file digest from the expected mount.
2. Have the lab owner place an idle test node in its normal power-saving state. Wait for the observed state transition. Submit the diagnostic with a constraint matching the intended lab node class. Capture controller and provisioning timestamps, successful registration and the diagnostic's startup and completion times.
3. Repeat independently across the selected node/image combinations, restoring a stable baseline before each repetition. Include an authorized bounded multi-node start if this is part of the acceptance contract. A one-node result does not characterize rack-level power, DHCP, image-distribution or storage contention.
4. In a separately approved disposable configuration, exercise a controlled resume failure only when the provisioner has a deterministic failure injection or safe simulation. Verify a late/unavailable node is not silently admitted to the tested workload. Record down/requeue behavior, job policy, alerts and provisioner cleanup rather than forcing a real power fault.

The diagnostic must fail if the expected accelerator class, mount or reference data is absent; otherwise a fast boot can look successful while the workload is unusable. A digest checks content identity, not storage performance. Keep benchmark traffic separate from the readiness probe.

## Use evidence to decide admission and capacity

Before the tests, set separate deadlines for registration, readiness and workload completion. Compare cold-start distributions and successful-completion ratios with these limits; report sample counts and exact observed extremes. Avoid presenting a small sample's percentile as a stable fleet-wide result.

Choose the registration timeout with measured boot variation, provisioning recovery expectations, and appropriate tail margin rather than simply increasing it until a fault is hidden. Limit start bursts according to the verified power, cooling, image and service-rate constraints. Add an application readiness gate where the deployment's provisioner and scheduler integration support one; don't treat that gate as a substitute for scheduler health.

If the test fails, keep the lab node unavailable to workload scheduling, preserve logs and use the lab owner's reviewed recovery procedure. Do not issue repeated forced resume/power cycles. Restore any approved test configuration change, verify node and job state, and repeat a known-good warm then cold canary before ending the test.

## Primary references and related engineering

- [SchedMD documentation index identifying version 26.11](https://slurm.schedmd.com/documentation.html).
- [SchedMD Slurm Power Saving Guide](https://slurm.schedmd.com/power_save.html).
- [SchedMD scontrol documentation](https://slurm.schedmd.com/scontrol.html).
- [SchedMD sacct documentation](https://slurm.schedmd.com/sacct.html).
- Related: [Slurm controller failover validation](/writing/slurm-controller-ha-failover-state-validation/), [maintenance queue impact](/writing/slurm-what-if-drain-maintenance-queue-impact/), and [GPU rack power feed failure domains](/writing/gpu-rack-power-feed-failure-domains/).

Related engineering method: [Verify shared mount identity before HPC node service admission](/writing/hpc-systemd-shared-mount-admission/).
