---
layout: post
title: "Audit Slurm Fair Tree before changing research allocation priorities"
seo_title: "Slurm Fair Tree: Account Shares, Decayed Usage and Priority"
description: "A scheduler-policy review using association hierarchy, Fair Tree ranking and usage decay to diagnose project-level scheduling equity."
summary: "Separate entitlement shares, decayed resource consumption, job priority and queue outcomes before administrators adjust Slurm fair-share policy."
date: "2026-12-26T12:03:00-05:00"
category: Scheduling
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/slurm-fair-tree-allocation-decay-review/
tags: [Slurm, HPC, Fair Share, Accounting, Scheduling]
content_type: Technical guide
domain: Workload orchestration
---

A researcher receiving ten percent of a published computing allocation can still see jobs wait behind another user. That is not necessarily incorrect scheduling. Slurm's Fair Tree ranking, association hierarchy, decayed consumption and the other weighted priority factors can produce an ordering that differs from a simple quota ledger. An allocation review should therefore start with the policy and the account relationships, not a direct modification to a user's shares.

This procedure complements [pending-job attribution](/writing/slurm-pending-job-causal-chain-explain/) and [Slurm accounting interpretation](/writing/slurm-efficiency-accounting-traps/). Its unit of analysis is the project and policy, not the reason reported for one pending job. It assumes `priority/multifactor`, working Slurm accounting and Fair Tree. The [official algorithm description](https://slurm.schedmd.com/fair_tree.html) notes that Fair Tree became the default in Slurm 19.05; check flags and configuration rather than relying on that default.

## 1. Preserve a point-in-time evidence set

With approved administrative permissions, collect a narrow, timestamped snapshot. These commands are read-only; avoid repeated polling and protect user and project names. The commands are documentation-reviewed, not run against a production cluster.

```bash
date -u
scontrol --version
scontrol show config | grep -E '^Priority(Type|Flags|Weight|DecayHalfLife|UsageResetPeriod|CalcPeriod)'
sshare -a -l -P
sacctmgr show assoc format=Cluster,Account,User,Partition,Fairshare
sprio -l
```

An ordinary user may see only associations allowed by the site's accounting visibility policy. Use a site-approved export from the scheduler owner rather than bypassing that restriction. Capture the account tree and distinguish a user's multiple associations. Two jobs under the same login name can be charged to different projects.

Record the actual billing-resource weights and partition-specific configuration. GPU, CPU and memory consumption are not necessarily weighted alike for fair share. A requested walltime is not itself the recorded consumption.

## 2. Compare peers at the right level

Fair Tree computes a local score within each group of sibling associations, then visits ranked subtrees. Comparing a user directly against a user from an unrelated branch can yield the wrong explanation. Trace each user's path back to the lowest shared ancestor. Compare the child branches at that boundary; only then inspect each child's members.

The essence of the level calculation, when the normalized usage is nonzero, is the ratio of normalized shares to normalized usage. For an **illustrative arithmetic model**, suppose two sibling project accounts each have half the assigned shares. Their effective normalized usage is 0.8 and 0.2. Their local scores are 0.625 and 2.5, respectively. At that level, the second account is favored; it does not follow that its next job must start first, nor are these scores the final fair-share factors.

A zero-usage branch receives special treatment; don't substitute a small arbitrary usage value and assume the resulting user rank is Slurm's. Ties and inherited shares, including explicit account behavior, must be interpreted using the configured algorithm and the actual `sshare` fields.

## 3. Treat decay as a memory of consumption, not a balance reset

The multifactor configuration's decay half-life controls how rapidly historical usage loses weight. For a simplified isolated usage contribution of U at time zero with no new use, the ideal exponential term after interval t is U multiplied by 2 raised to −t/H, where H is the configured half-life. Normalized usage depends also on other associations' changing contributions and Slurm's accounting update cycle, so this is not a prediction of exact job priority.

A useful before-and-after policy experiment uses the same timestamped workload records, hypothetical half-life settings and ranked project cohorts. Avoid altering live shares to test a hypothesis. In particular, `PriorityUsageResetPeriod` and decay are distinct controls. Do not treat a reset as a routine troubleshooting step: it changes the historical information used by the scheduler.

## 4. Validate against observed service outcomes

Take two approved snapshots around a complete representative reporting interval and compare:

| Measure | Interpretive limit |
| --- | --- |
| Raw and normalized shares | Policy inputs, not a guaranteed percentage of immediate allocation. |
| Effective usage and Level FS | Local relative consumption and sibling score; compare peer branches. |
| Computed fair-share factor | One contribution to priority; not a predicted start time. |
| Eligible-to-start delay | Filter by comparable resource shape, account, partition, QOS and time window. |
| Allocated and useful resource-hours | Include failed/cancelled runs and separate resource allocation from successful scientific work. |

For a disagreement, first reconstruct the budget distribution and association path. Next examine billing-weight or job-account mistakes. Only then assess whether changing weights or half-life would address the observed policy target. If an apparent unfairness appears only for jobs requesting rare topology or large contiguous node sets, replay the resource constraints; raising priority may not make those jobs feasible.

Require an agreed policy goal such as preserving access for recently under-served research projects without indefinite starvation of other work. Stage changes against a replay or separate test controller, preserve baseline configuration and verify the next full observation window. Roll back if eligible jobs in otherwise comparable cohorts become systematically worse against the agreed criteria. No universal fair-share tuning value replaces deliberate project allocation governance.

**Sources:** [Fair Tree algorithm](https://slurm.schedmd.com/fair_tree.html), [priority/multifactor](https://slurm.schedmd.com/priority_multifactor.html), [sshare](https://slurm.schedmd.com/sshare.html), [sprio](https://slurm.schedmd.com/sprio.html), [Slurm configuration](https://slurm.schedmd.com/slurm.conf.html).

[More in the HPC engineering field library](/guides/engineering-field-library/#scientific-workloads).
