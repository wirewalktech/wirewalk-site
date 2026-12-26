---
layout: post
title: "Reconcile Slurm license reservations with the solver's actual token demand"
seo_title: "Slurm License Scheduling: Token Admission and Reconciliation"
description: "Build a practical admission and reconciliation test for finite scientific software license pools without mistaking scheduler reservations for license-server checkouts."
summary: "Keep finite token capacity, actual license demand and solver success aligned so that licensed HPC jobs do not waste expensive compute allocations."
date: "2026-12-26T12:03:00-05:00"
category: Scheduling
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/slurm-license-token-admission-reconciliation/
tags: [Slurm, HPC, Scientific Computing, Scheduling, Procurement]
content_type: Technical guide
domain: Workload orchestration
---

A commercial scientific solver can spend the first minutes of an expensive GPU or CPU allocation waiting for a software token. Even worse, a scheduler's license counter can look healthy while the license server rejects the exact feature or solver configuration that a job needs. These are different systems, and neither counter proves that the other agreed to a checkout.

In a shared research cluster, license-aware admission is a capacity-management problem. It should be designed around actual feature units and accounting evidence, not assumptions about a vendor's legal terms or license entitlement. Consult the authorized vendor and institutional administrators for the exact license metric and policy.

## 1. Establish an admission contract

SchedMD's [license guide](https://slurm.schedmd.com/licenses.html), reviewed December 26, 2026, describes local licenses as cluster-level resources configured in `slurm.conf` and remote licenses as scheduler-database resources assigned to clusters. A remote resource is not automatically synchronized with an external vendor license manager. Site integration is an additional responsibility.

For each feature class, agree a bounded test entitlement and record:

| Field | Why it matters |
| --- | --- |
| Scheduler pool name | The resource name submitted to Slurm. It can differ from the vendor's feature name. |
| Vendor feature and unit | What the solver actually requests: a base seat, an accelerator add-on or a rank-related unit. |
| Request calculation | Derived from the supported job configuration, not from a guessed CPU-per-token rule. |
| Available operational capacity | Approved test entitlement less capacity explicitly reserved for other consumers; distinguish this from total entitlement. |
| Checkout and release conditions | Observable vendor-supported events or counters, subject to authorized administrative access. |
| Failure policy | Bound startup waiting, preserve solver diagnostics and return capacity rather than spin indefinitely. |

Use a dedicated staging pool, not the global production pool. For projects sharing a vendor server with interactive clients outside Slurm, reserve headroom or adopt an explicitly coordinated integration; a Slurm counter alone cannot enforce external admissions.

## 2. Observe scheduler state before changing anything

Run the following read-only commands once using the site's approved scope. `scontrol show lic` reveals the installed scheduler's resource names and current state; `sacctmgr` visibility depends on accounting permissions and its database service. Check command help for the installed release.

```bash
scontrol --version
scontrol show lic
sacctmgr show resource
squeue -u "$USER" -o '%i %T %R'
```

Cross-reference the vendor-provided inventory for the same timestamp. Do not scan license endpoints, collect other institutions' private usage data, or alter service state. Preserve only redacted aggregate units and the permitted test identities.

For a preconfigured test pool called `solver_stage`, submit a minimal authorized solver input that legitimately checks out the matching test feature. The command below assumes that `solver-staging.sh` has been written and validated for that solver; it is not an installation recipe.

```bash
sbatch --time=00:05:00 --ntasks=1 \
  --licenses=solver_stage:1 solver-staging.sh
```

Inspect the resulting job and scheduler counters while it runs and after completion:

```bash
scontrol show job "$jobid"
scontrol show lic
sacct -j "$jobid" -o JobID,State,ExitCode,Elapsed,ReqTRES,AllocTRES
```

Set `jobid` to the returned identifier. Slurm may record requested and allocated resources differently depending on accounting configuration and version. Verify that license TRES is tracked if billing or audit depends on those fields.

## 3. Test mismatches, not merely successful checkout

Use approved fixture capacity and submit a second tiny job requiring more tokens than remain available. It should wait rather than begin a solver session that cannot be admitted. Establish whether the pending reason actually reflects license constraints; other eligibility checks can prevent a definitive reason.

Next use a vendor-supported, non-destructive rejection case in an isolated pool: configure a staging input with a deliberately unavailable test feature or a known unsupported request. The wrapper must record rejection, stop early and let Slurm relinquish the allocation. This test does not require stopping any service or obtaining additional licenses.

Finally repeat the success case and compare scheduler release time with checkout release. A solver process that exits may not be the sole process owning a license. Use the supported vendor mechanism to confirm release, including any documented linger or grace interval.

Distinguish three counts at each sample:

- **R:** scheduler reservations, including jobs that have not checked out a feature yet.
- **V:** observed vendor checkouts associated with this controlled cohort.
- **O:** approved outside-cohort checkouts, if observable.

A positive difference R − V can be legitimate between scheduling and acquisition. A negative difference after aligning feature and time intervals is a reconciliation lead, not proof of unauthorized use. Extra entitlements, overlapping features, multiple processes and timing artifacts all affect the mapping.

## 4. Decide whether to raise compute capacity or fix the gate

For the simple case where each running job uses one equivalent token and one equivalent node exclusively, effective concurrency cannot exceed the smaller of the two authorized capacities. Real requests may consume different numbers of tokens and GPUs, requiring a workload-mix model rather than one ratio.

Record elapsed time to checkout, elapsed time to accepted output, rejection rate and node/GPU-hours lost to waiting. Estimate compute and license opportunity cost using the institution's actual prices instead of published speculative rates. A bigger cluster does not fix a bottleneck in an independent license pool.

Before any scheduling policy change, preserve the authorized prior resource configuration and test it on a staging controller. Roll back if the policy incorrectly rejects valid feature requests, permits infeasible assignments or leaves allocations waiting after the bounded startup interval. Do not automatically increase scheduler license counts beyond the independently confirmed capacity.

**Sources:** [SchedMD licenses](https://slurm.schedmd.com/licenses.html), [Trackable resources](https://slurm.schedmd.com/tres.html), [sacct](https://slurm.schedmd.com/sacct.html). This is a documentation-supported acceptance method, not a tested license-server integration.

[More in the HPC engineering field library](/guides/engineering-field-library/#scientific-workloads).
