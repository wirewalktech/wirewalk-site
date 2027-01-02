---
title: "Test the maintenance window against the queue before you announce it"
date: "2026-12-22 08:30:00 -0500"
category: "HPC Operations"
tags: ["Slurm", "Scheduling", "Maintenance", "Change Control", "Open Tools"]
summary: "Before draining nodes or creating a maintenance reservation, plan the queue with and without the change and read the difference: which jobs slip, by how much, and which running jobs will still be on the nodes."
seo_title: "Slurm Maintenance Windows: Measure Queue Impact Before Draining"
description: "Plan a Slurm queue with and without a proposed drain or maintenance reservation to see which pending jobs are delayed and which running jobs overlap the window, with an open what-if tool."
---

A maintenance reservation is easy to create and hard to reason about. The nodes are known. The effect on the queue is not, because backfill stops placing any job whose time limit would run into the window. A four-hour window on eight nodes can push a twelve-hour job back by a day, and nobody finds out until the owner asks why it has not started.

The effect can be measured before the change is made. This is the method, and the open [what-if tool](/lab/slurm-tools/) I use for it.

## Plan the queue twice

Take the current state: running jobs with their limits, pending jobs with their priorities, node states, reservations. Build the plan Slurm's backfill would build from it. That is the baseline.

Apply the proposed change to a copy of the state, plan again, and compare start times job by job. Jobs whose start moved later are the cost of the change. Jobs that moved earlier are a side effect worth knowing about. Jobs that can no longer be placed at all are a problem to fix before the announcement.

This capture is from a Slurm 25.11 test controller. Two nodes are to be taken out for four hours, starting three hours from now:

```console
$ wwslurm whatif --drain 'gpu[01-02]' --start +3h --until +7h
Planned 2 pending job(s) from state at 2026-12-22 10:18:56.
Delayed: 1   sooner: 0   can no longer be placed: 0
Median delay 3h00m, worst 3h00m, 9.0 node-hours pushed back.
Running job 1 holds gpu[01-02] until 2026-12-22 14:18:44, past the start of the drain window.

  JOBID     USER        N  WAS                 NOW                 CHANGE
  3         root        3  2026-12-22 14:18:44 2026-12-22 17:18:56 +3h00m
```

Two findings. A three-node, eight-hour job that would have started at 14:18 now starts at 17:18, after the window. And job 1 is still running on both nodes when the window opens, so the nodes will not actually be free at the planned time unless that job finishes early or is dealt with.

The second finding is the one that saves a weekend. The window as proposed does not work. Moving it an hour later costs nothing extra and removes the conflict.

## Changes worth testing

The same comparison works for anything that alters supply or demand:

| Question | Command |
|---|---|
| What does returning a drained node buy? | `wwslurm whatif --resume gpu04` |
| When would a 16-GPU, 12-hour job start, and whom does it delay? | `wwslurm whatif --submit partition=gpu,nodes=4,gpus=16,time=12h,priority=top` |
| What do four more nodes do for the queue? | `wwslurm whatif --add-nodes 'gpu[09-12]:like=gpu01'` |
| What if that stuck job were cancelled? | `wwslurm whatif --cancel 88213` |

Returning the drained node on the test cluster moved one waiting job from 11:48 to immediately. That is a concrete number to put next to the repair ticket.

## Put it in the change request

The command exits with status 2 when any job is delayed past a limit you set, or can no longer be placed:

```bash
wwslurm snapshot -o queue.json
wwslurm whatif --snapshot queue.json --scenario window.json --fail-over 4h
```

A snapshot file makes the check repeatable: the reviewer runs the same comparison against the same state. A scenario file holds the window so the request and the test describe the same change.

## How far to trust it

On the test controller the planner's start times matched `squeue --start` within one minute for the jobs Slurm had estimated. I treat that comparison as the acceptance test on any cluster: plan the queue, compare with Slurm's estimates, and investigate disagreements before using the tool for decisions.

The limits are the limits of any forecast built from time limits. Jobs finish early. New work arrives. The planner does not model association or QOS limits, fair-share drift, preemption or topology. Both plans share those blind spots, which is why the comparison between them is more reliable than either start time taken alone. Use the output to rank options and find conflicts. Do not quote a start time to a researcher as a promise.

Planning cost grows with queue depth and node count. One thousand pending jobs on five hundred nodes took about nine seconds on a two-core machine. A depth limit keeps it bounded on larger systems, at the price of not planning the tail of the queue.

The code, unit tests and the end-to-end test script are in the [wirewalk-research repository](https://github.com/wirewalktech/wirewalk-research/tree/main/slurm-tools).

Read next: [A pending Slurm job deserves a cause, not a reason code](/writing/slurm-pending-job-causal-chain-explain/), [Redfish firmware rollouts for HPC: from inventory to verified readmission](/writing/redfish-firmware-rollout-slurm-admission-gates/).

Related engineering method: [Qualify the Slurm reservation window before accepting a fixed-node benchmark](/writing/slurm-fixed-reservation-acceptance-window/).
