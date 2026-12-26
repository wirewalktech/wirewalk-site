---
layout: post
title: "How to bring up AMD Helios and validate it with Slurm"
seo_title: "How to bring up AMD Helios and validate it with Slurm"
description: "Bring Helios into service in stages, with GPU inventory, RCCL connectivity, placement and checkpoint recovery checks."
summary: "Bring Helios into service in stages, with GPU inventory, RCCL connectivity, placement and checkpoint recovery checks."
date: "2026-12-06T17:35:00-05:00"
category: HPC
permalink: /writing/bring-up-amd-helios-with-slurm/
tags: ["AMD","GPU","Slurm"]
---

An AMD Helios acceptance run should show which link domain each job exercised. [AMD describes a rack-scale UALink over Ethernet design](https://www.amd.com/en/products/rackscale-solutions/helios.html). [HPE identifies the switch roles in its validated implementation](https://www.hpe.com/us/en/newsroom/press-release/2026/12/hpe-and-amd-accelerate-open-at-scale-ai-infrastructure-solutions.html). Use the delivered bill of materials for device counts, approved firmware and physical limits.

## Keep the acceptance partition isolated

Before workload testing, obtain the facilities and integrator sign-off for cooling, power and hardware health. Record serial and device identities, switch and NIC firmware, ROCm and RCCL versions, and the exact container digest. Use a Slurm test partition or reservation. From a job allocation, record GPU visibility and verify that each rank is bound to the intended device.

```bash
scontrol show job "$SLURM_JOB_ID"
amd-smi list
rocminfo
```

Capture the rank-to-device map inside the actual test launcher. If observed devices differ from the requested allocation, resolve scheduler and container isolation before comparing performance.

### Try it on your own system

Print what Slurm handed each task before any benchmark runs. From inside the test allocation, with the same task and GPU options as the real launch:

```bash
scontrol -d show job "$SLURM_JOB_ID"
srun --label bash -c 'echo "$(hostname) ROCR=$ROCR_VISIBLE_DEVICES CUDA=$CUDA_VISIBLE_DEVICES"' | sort -n
```

`--label` prefixes each line with the task number, so the output is the rank-to-device map as Slurm sees it. Check that every task shows the devices you intended and that no two ranks share a device unless you asked for that. Slurm's [gres.conf documentation](https://slurm.schedmd.com/gres.conf.html) notes a known ROCm issue when both variables are set, because the runtime processes `ROCR_VISIBLE_DEVICES` first and `CUDA_VISIBLE_DEVICES` second. It recommends `Flags=amd_gpu_env` for AMD GPUs so only the ROCm variable is set. If the `CUDA=` field is not empty, review that setting.

## Move one boundary at a time

| Stage | Acceptance check |
|---|---|
| One tray | Correct results, expected GPUs visible, and repeatable intra-tray timing. |
| Multiple trays in one rack | Confirm the ranks cross tray boundaries and that observed traffic agrees with the rack-scale path. |
| Two racks | Confirm the scale-out path and measure small-message latency and large-message throughput. |
| Production rehearsal | Run an ordinary Slurm job and restore a durable checkpoint into a fresh allocation. |

Use a pinned build of RCCL Tests and the site-qualified launcher. The [AMD acceptance guide](https://instinct.docs.amd.com/projects/system-acceptance/en/latest/common/rccl-benchmarking.html) describes MPI-enabled multi-node testing. Sweep message sizes with all-reduce and add all-to-all when the production model uses expert parallelism. Compare runs with the same per-rank payload, datatype and repetitions. Record rank count and topology alongside latency and bandwidth so differences in the workload remain visible.

## Sign off on recovery

Write and restore a representative checkpoint. Verify numerical correctness and the first resumed step, and capture the time spent waiting for workers, mounting storage and loading state. Agree on limits against a documented baseline before testing. Keep the job IDs, software manifest and switch evidence with the acceptance record.

See the [QFX5250 commissioning guide](/writing/commission-juniper-qfx5250-for-helios/) for the Ethernet side.
