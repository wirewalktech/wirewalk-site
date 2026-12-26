---
title: 'NVIDIA MIG with Slurm: make GPU profiles a reliable scheduling contract'
date: 2026-03-30 10:00:00 -0400
category: GPU Infrastructure
tags:
- NVIDIA GPUs
- Slurm
- MIG
- CUDA
summary: Qualify fixed MIG layouts, device isolation, profile naming and accounting before offering GPU slices to
  research users through Slurm.
seo_title: 'NVIDIA MIG with Slurm: Profiles, Isolation and Admission'
description: Validate fixed NVIDIA MIG layouts in Slurm, including profile discovery, device isolation, container
  access and the limits of per-instance accounting.
---

A small GPU job may need only a fraction of a large accelerator's memory and compute capacity. NVIDIA Multi-Instance GPU can make that capacity useful to more researchers, but only if the scheduler's description matches the instances that exist on the node.

The difficult part is maintaining that agreement across boot, driver changes and container launches. Treat a MIG layout as a qualified node configuration. A user asking for one GPU slice should receive a known resource, not whichever profile happened to be left by the previous maintenance session.

This discussion focuses on established A100 and H100-era MIG operation. Profiles, enumeration and communication capabilities vary with GPU generation and driver release; do not transfer one platform's behavior to another without testing it.

## Start from the workload's memory requirement

Measure peak device memory for a representative run, including initialization, evaluation and checkpoint operations. A model that fits during steady-state training may fail when evaluation uses a different batch or an optimizer allocates additional state.

Choose profile candidates from the supported combinations on the actual GPU. Profile names are not interchangeable between devices with different memory capacities. Preserve the NVIDIA-reported name, driver version and instance inventory in the qualification record.

[NVIDIA's MIG deployment guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/deployment-considerations.html) describes platform-dependent mode and reset considerations. Establish whether the mode and configured instances survive the lifecycle events your site uses. A reboot test matters even if the previous node seemed persistent.

**Why the reboot test answers differently on A100 and H100.** NVIDIA's [MIG getting-started guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/getting-started-with-mig.html) documents two behaviors. An Ampere GPU keeps its MIG mode in a status bit in the GPU InfoROM, so the mode is still enabled after a reboot. Hopper and later GPUs have no such bit: the mode lasts only while the driver's kernel modules stay loaded, and a module reload turns it off. On both, the GPU instances themselves are gone after a reboot and something has to recreate them, which is the job NVIDIA assigns to `mig-parted` and a systemd unit. A runbook proven on A100 nodes therefore skips a step that H100 nodes need.

## Keep partitioning outside ordinary job startup

The [Slurm GRES guide](https://slurm.schedmd.com/gres.html) describes treating preconfigured MIG instances as GPU resources. Its MIG support expects the instances to exist; the ordinary scheduling mechanism is not a dynamic partition planner.

Drain a node before changing a qualified layout. Stop affected clients through the supported maintenance process, configure the intended profiles, then reconcile the inventory with Slurm before admitting jobs. Running a profile-changing command in a user's prolog creates races between jobs and makes failure recovery harder to explain.

Maintain explicit node classes if the service offers different layouts. A whole-GPU training node and a node serving smaller independent workloads have different admission tests. Keeping a few stable classes is often easier to operate than promising arbitrary combinations for every submission.

## Validate discovery before writing resource names

Read the device inventory on the node:

{% include terminal-figure.html key="nvidia-mig-slurm-profile-admission" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the original commands</summary>

```bash
nvidia-smi -L
nvidia-smi --query-gpu=name,uuid,driver_version --format=csv
slurmd -G
```

</details>

Run `slurmd -G` in the configured node environment with the permissions appropriate to the site; it tests and prints GRES information rather than proving an allocation can use it. Review its diagnostics, including ignored devices and mismatches.

Use the supported NVML-based discovery and profile-type rules for the installed Slurm version. Do not invent a friendly type string and assume discovery will match it. Confirm what users should request, what `scontrol show node` advertises and which profile a real task receives.

### Try it on your own system

On a MIG node, compare what the driver has with what Slurm advertises:

```bash
nvidia-smi --query-gpu=pci.bus_id,mig.mode.current --format=csv
nvidia-smi -L | grep -c MIG
scontrol show node <nodename> | grep -i gres
```

The count of MIG devices from `nvidia-smi -L` should equal the MIG instance count in the node's `Gres=` line. Per the GRES guide, any type string there has to be a substring of the MIG profile name that `slurmd` logs at `debug2`, so a type that was typed from memory is the first thing to check when the two disagree.

## Test isolation through the launch path

Run two allocations concurrently on separate instances. In each, record visible devices and execute a small workload that allocates and uses the assigned GPU memory. Confirm that one job cannot open the other's device through the access paths available to an ordinary user.

Repeat inside the supported container runtime. Environment variables that restrict visibility are not a substitute for device-access enforcement. The scheduler, cgroups, NVIDIA capability devices and runtime integration must agree on the resource boundary.

Ask for more memory than the profile provides in an intentionally bounded test. The expected result is a contained application failure, with the neighboring allocation still operating correctly. This is a useful negative test; it is not a recommendation to stress production users' instances.

## Keep accounting limitations visible

An allocation record and a utilization measurement answer different questions. Slurm documents limitations in GPU utilization and memory accounting for MIG through its NVML path. Do not turn missing per-instance measurements into zeros or conclude that a scheduled instance was idle.

Design dashboards around what the installed monitoring stack actually supports. Record stable parent-GPU identity as well as the current instance identity. Recreating instances can change identifiers; joining historical measurements by a transient index alone can assign yesterday's workload to today's instance.

Use application completion and elapsed time to evaluate whether the service helps users. A high count of allocated slices is not sufficient evidence of useful throughput, especially if profiles are too small and jobs repeatedly fail or reduce batch size excessively.

## Test the research workflow, including its limits

A single-device notebook, independent inference jobs and tightly coupled multi-GPU training impose different requirements. Validate the exact CUDA, framework and communication-library combination for the intended workload. MIG's supported communication behavior has changed across software and hardware generations, so a blanket promise about peer access or collective support is inappropriate.

Include restart, checkpoint load and ordinary job cleanup in the acceptance test. After an allocation ends, confirm that its processes are gone and the next user receives a clean resource. Where site policy requires additional isolation, assess that policy independently of the profile's capacity partitioning.

Finally, reboot the drained canary and repeat discovery and one real allocation. Save the successful layout, manifests and scheduler configuration as a release unit. That turns MIG from a one-time partitioning exercise into a service whose behavior researchers can plan around.

For whole-node enforcement checks, see [Slurm CPU, memory and GPU isolation](/writing/slurm-cgroup-v2-gpu-isolation-validation/).
