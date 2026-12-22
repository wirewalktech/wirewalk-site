---
title: "Preempt the Slurm job with the least to lose"
date: "2026-12-22 09:00:00 -0500"
category: "HPC Operations"
tags: ["Slurm", "Preemption", "Checkpointing", "NVIDIA GPUs", "Open Tools"]
summary: "Stock Slurm chooses preemption victims by tier and job size. A small preempt plugin orders them by work lost since the last checkpoint instead, and a side-by-side test shows the choice change."
seo_title: "Checkpoint-Aware Slurm Preemption: Order Victims by Lost Work"
description: "A Slurm preempt plugin that orders eligible victims by node-minutes lost since their last reported checkpoint, with a side-by-side test against preempt/partition_prio on Slurm 25.11."
---

When a high-priority job needs nodes, Slurm decides which running jobs to preempt. The stock plugins decide who is eligible by QOS or partition tier, then order the eligible jobs by tier and size, or youngest first if you ask for that. None of those orderings knows what the victim loses.

Consider two four-GPU training jobs in the same tier. One wrote a checkpoint thirty seconds ago. The other has run nine hours since its last save. Requeueing the first costs thirty seconds of GPU time. Requeueing the second costs nine hours. Stock Slurm treats them as equal and takes whichever comes first in its list.

## Order victims by work lost

The fix is narrow. Slurm's preempt plugin interface has a function that returns a sort key for each candidate; the lowest key is preempted first. In `preempt/qos` and `preempt/partition_prio` the key is the tier in the high bits and the node count in the low bits.

`preempt/lostwork` keeps the tier in the high bits, so a lower tier is always taken before a higher one, and puts the work lost in the low bits: time since the job's last reported checkpoint, or since it started if it never reported one, multiplied by its node count. The rules for who may preempt whom are copied from the stock plugins unchanged.

A job reports a checkpoint by writing `ckpt=<unix time>` into its comment:

```bash
# in the training loop's checkpoint hook, or after the save in a batch script
scontrol update JobId=$SLURM_JOB_ID Comment="ckpt=$(date +%s)"
```

A mark from before the current run began, or from the future, is ignored.

## A side-by-side test

I built the plugin against Slurm 25.11 and ran the same scenario under both plugins on a test controller: four GPU nodes, four identical one-node jobs in a low-tier partition, then a two-node job submitted to a partition with a higher `PriorityTier` over the same nodes. `PreemptMode=REQUEUE` in both runs.

With `PreemptType=preempt/partition_prio`, no checkpoints involved:

```text
1 work1 PENDING BeginTime
2 work2 PENDING BeginTime
3 work3 RUNNING None gpu03
4 work4 RUNNING None gpu04
5 urgent RUNNING None gpu[01-02]
preempted JobId=1 has been requeued to reclaim resources for JobId=5
preempted JobId=2 has been requeued to reclaim resources for JobId=5
```

Jobs 1 and 2 go, because they are first in the list.

With `PreemptType=preempt/lostwork`, after jobs 3 and 4 report a checkpoint and jobs 1 and 2 report nothing:

```text
3 work3 RUNNING gpu03 ckpt=1797951567
4 work4 RUNNING gpu04 ckpt=1797951567

1 work1 RUNNING None gpu01
2 work2 RUNNING None gpu02
3 work3 PENDING BeginTime
4 work4 PENDING BeginTime
5 urgent RUNNING None gpu[03-04]
preempted JobId=3 has been requeued to reclaim resources for JobId=5
preempted JobId=4 has been requeued to reclaim resources for JobId=5
```

The victims flip to the two jobs that just saved. A third run with checkpoints on jobs 2 and 4 requeued jobs 2 and 4. The script that runs all three is in the repository's integration tests.

## What this does and does not show

It shows the plugin loads, the ordering works, and Slurm's node selection follows it in a simple case. It was tested with partition-tier preemption on eight nodes on one host. The QOS path uses the stock `preempt/qos` rules but was not exercised, because the test controller had no accounting database. It has not run on a production cluster.

Three things to settle before using it for real work:

**Incentives.** A job that reports checkpoints becomes a likelier victim and a cheaper one. A job that never reports is protected only by being expensive to kill. That is the intended trade, but users should hear it from you first. If someone games it by never reporting, their job is still eligible; it is simply taken after the ones that would lose less.

**Honesty of the mark.** The scheduler trusts the timestamp. A job can claim a checkpoint it did not write. The person hurt by that is the job's own owner, who loses the work, so the incentive to lie is weak. The restart still has to work; see [Slurm checkpoint signals and requeue](/writing/slurm-checkpoint-signals-requeue-contract/) for testing that contract.

**Selection is not only ordering.** Slurm also has to assemble a set of nodes that fits the preemptor. With topology or specific-node constraints, the cheapest victims may not form a usable set, and Slurm will take what does. The plugin changes the order candidates are tried in, not the constraint solving.

Leave `PreemptParameters=youngest_first` unset. It bypasses the plugin's ordering entirely.

## Building it

The plugin is one C file. Build it against a configured source tree of the Slurm version your controller runs, install it into `PluginDir`, set `PreemptType=preempt/lostwork` and restart `slurmctld`. Because it is derived from Slurm's own preempt plugins it is licensed GPL-2.0-or-later.

Source, Makefile and tests are in the [wirewalk-research repository](https://github.com/wirewalktech/wirewalk-research/tree/main/slurm-tools/plugins/preempt_lostwork), alongside the rest of the [Slurm tools](/lab/slurm-tools/).

Read next: [Slurm checkpoint signals and requeue: make a restarted job continue the experiment](/writing/slurm-checkpoint-signals-requeue-contract/), [A pending Slurm job deserves a cause, not a reason code](/writing/slurm-pending-job-causal-chain-explain/).
