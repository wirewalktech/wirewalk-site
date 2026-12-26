---
title: "Lustre operations: metadata, target imbalance and AI pipeline stalls"
category: Parallel Storage
tags: ["Lustre", "Parallel Storage", "Operations", "AI Training"]
summary: "Investigate Lustre metadata latency, per-target capacity, slow clients and AI pipeline stalls with scoped checks, workload evidence, and an operations handoff."
date: "2026-10-11"
last_reviewed: "2026-10-18"
series: "AI and HPC storage engineering"
seo_title: "Lustre Troubleshooting: Metadata, Capacity and AI Stalls"
description: "Investigate Lustre metadata latency, per-target capacity and slow clients when AI pipelines stall, using scoped checks and workload evidence."
---

If a Lustre job stalls despite available capacity, find out which operation is waiting. File creation, data transfer and a delayed training rank lead to different checks. A successful mount and a comfortable filesystem total leave all of those questions open.

The sequence below follows metadata, target distribution and client behavior against the application's timing. These are proposed diagnostic checks, not an account of a production incident.

<figure class="lab-figure"><img src="/assets/diagrams/lustre-metadata-capacity-performance-operations.svg" alt="A Lustre client sending open, create, stat, list and unlink to the metadata servers and targets, and read and write to the object storage targets, with one of six OSTs highlighted." width="960" height="456" loading="lazy" decoding="async"><figcaption><strong>Two kinds of server, two kinds of wait.</strong> Start from the operation the job is stuck on and follow its arrow; the highlighted OST shows how one target can hold up some files while the total looks healthy.</figcaption></figure>

## Start with the affected operation and time window

Ask whether the job is delayed opening files, listing directories, reading samples, writing checkpoints or closing output. Record the job allocation, affected clients and a precise interval.

Collect recent errors and client/server state using the site's established monitoring and support procedures. Preserve evidence before restarting services. A restart can remove symptoms and the information needed to explain them, while introducing recovery work for other clients.

Compare affected and unaffected jobs with similar access patterns. A read-heavy training run and a metadata-heavy preprocessing job are not interchangeable controls.

## Check capacity at target granularity

A bounded read-only starting point is:

{% include terminal-figure.html key="lustre-metadata-capacity-performance-operations" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```bash
lfs df -h /path/to/lustre
lfs df -i /path/to/lustre
```

</details>

Interpret output with the installed release's documentation and the storage team. Capacity in bytes and inode availability answer different questions. Per-target state matters; a reassuring total does not prove that a specific allocation or layout has usable headroom.

The project's [Lustre internals overview](https://wiki.lustre.org/Understanding_Lustre_Internals) explains the separation of metadata and object-storage components and the role of client tools. Use that separation to choose which metrics to investigate rather than treating the filesystem as one disk.

## Identify metadata-heavy pipeline behavior

Repeated recursive scans, many tiny files, repeated existence checks and simultaneous job startup can create substantial metadata work without large byte counts. Inspect the application's behavior before assuming that more data bandwidth will help.

Use a sampled, representative namespace and controlled concurrency for measurement. Avoid repeatedly walking the full production tree as a diagnostic shortcut; the check itself adds work to the system being investigated.

Potential application changes include using a precomputed manifest, avoiding duplicate discovery passes and evaluating a sharded dataset format. Validate correctness, sample coverage and update behavior along with speed. A stale manifest that silently omits new data is a pipeline defect.

## Inspect file layout and target load together

Use `lfs getstripe` on a small representative set of files and compare those layouts with target-level load during the affected interval. Do not infer data placement solely from the directory name or current default.

Lustre's [file layout documentation](https://wiki.lustre.org/Configuring_Lustre_File_Striping) explains layout inspection and defaults for new files. A proposal to relocate existing data needs a separate plan: supported tooling, available space, expected load, interruption behavior and rollback or recovery.

Target imbalance may explain a result, but the same symptom can come from application serialization or a client bottleneck. Confirm that the busy target is on the critical path before changing placement.

## Follow the slowest training rank

In distributed AI jobs, record loader wait and step duration by rank. A single delayed participant can determine when the whole job reaches its next synchronization point. Compare that rank's CPU allocation, preprocessing, memory pressure, filesystem access and network counters with its peers.

Use interval counter changes and aligned timestamps. A large historical error total is less useful than evidence that errors increased while the job stalled. Likewise, healthy cluster-wide throughput does not rule out one client's delayed requests.

Test a prepared batch to separate model execution from input delivery. If the model remains slow without storage reads, pursue compute, communication or software configuration before tuning the filesystem.

## Try it

On an affected client, during the slow interval, take two snapshots of the client's own operation counters a minute apart. `lctl get_param llite.*.stats` is the client-side view described in the Lustre wiki's [I/O monitoring page](https://wiki.lustre.org/Lustre_IO_Monitoring); reading it changes nothing.

```bash
lctl get_param llite.*.stats > /tmp/llite.before
sleep 60
lctl get_param llite.*.stats > /tmp/llite.after
diff /tmp/llite.before /tmp/llite.after
```

Look at which sample counts moved. A minute dominated by `open`, `close` and `getattr` with little change in `read_bytes` points at metadata; the reverse points at the data path. Repeat on an unaffected client for the control.

## Hand off an actionable operational record

A good storage escalation includes job IDs, timestamps, affected operations, representative paths safe to share, client versions, file layouts, per-target capacity and load, errors and the exact reproduction scope. Redact research data and credentials.

For a planned fix, define the expected improvement and the guardrails: application throughput, tail latency, impact on neighboring jobs and recovery state. Stop if the intervention compromises availability or exceeds its agreed scope.

After the change, repeat the same workload and compare its throughput, tail latency and errors. Keep any remaining slowdown visible in the handoff.

Read next: [Lustre stripe layout experiments](/writing/lustre-striping-ai-hpc-workloads/), [PyTorch loader diagnosis](/writing/pytorch-dataloader-bottlenecks-hpc-gpu-training/), and [distributed checkpoint recovery](/writing/distributed-ai-checkpoint-storage-restart-testing/).
