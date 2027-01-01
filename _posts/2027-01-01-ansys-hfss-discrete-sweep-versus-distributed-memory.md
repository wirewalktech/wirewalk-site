---
layout: post
title: 'Ansys HFSS: size frequency sweep concurrency separately from solver memory'
seo_title: Ansys HFSS HPC Distributed Frequency Sweep and Memory Sizing
description: Qualify HFSS 2025 R1 discrete frequency sweeps and distributed-memory
  solution settings against matched mesh, S-parameters, and RAM.
summary: Compare parallel frequency points with cores per solve and memory capacity
  under a fixed engineering acceptance contract.
date: '2027-01-01T08:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ansys-hfss-discrete-sweep-versus-distributed-memory/
tags:
- Ansys HFSS
- Electromagnetics
- CPU
- MPI
- Memory
content_type: How-to
domain: HPC application performance
application: Ansys HFSS
app_family: commercial-simulation
---

An electromagnetic simulation may require more memory for an individual solve, or a frequency sweep may simply have many independent solve points. These constraints are different. A distributed-memory run can help a single large problem fit, whereas concurrent sweep work can improve throughput only if memory, licensing and support for the specific solution type allow it.

The documented scope is HFSS 2025 R1 and the Ansys [distributed analysis](https://ansyshelp.ansys.com/public/views/secured/electronics/v251/en/Subsystems/HFSS/Content/HPC/DistributedAnalysis.htm), [configuration selection](https://ansyshelp.ansys.com/public/views/secured/electronics/v251/en/Subsystems/HFSS/Content/HPC/SelectinganOptimalConfigurationforDistributedAnalysis.htm) and [frequency sweep](https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v251/en/Subsystems/HFSS/Content/HFSS/AddingaFrequencySweepHFSS.htm) references. This is a documentation-based procedure. It does not represent a measured HFSS solve or a license entitlement.

## Define one matched model and sweep

Choose an approved Driven solution with a discrete frequency list and a validated adaptive setup. Keep geometry, port modes and excitations, material parameters, boundaries, mesh refinement policy, solver selection, frequencies, sweep type and output field saving unchanged. Retain a clean project copy and unique result directory for each candidate. Some layouts and solution types have restrictions on distributed sweep processing; confirm the supported combination in the exact release before enabling it.

Use an allocation with supported MPI, software versions, memory and CPU resources. Confirm HPC rights and any concurrent task licensing with the organization's license administrator. Do not model license-unit consumption from core count without the installed entitlement and rule set.

## Compare frequency concurrency and inner solve size

The 2025 R1 documentation identifies the Analysis Configuration options for machines and cores. Use Tools > Options > HPC and Analysis Options in the documented interface. Preserve the original configuration and add a named staging profile. For each run, record active settings, chosen machine list and allocation. Do not use machines that are outside the reservation.

At a fixed eight-core reservation, first establish the current profile and observe the actual frequency processing and peak memory. Where the selected solution supports distributed sweep execution, evaluate lower concurrency with more cores per task against more concurrent frequency tasks with fewer cores each. Avoid assuming that every frequency or solution has an identical RAM requirement. The frequency-point results can consume storage as well, especially when fields are saved.

Separate adaptive meshing elapsed time from complete sweep elapsed time. If the single-frequency solve cannot fit on one node at the target mesh, test supported distributed memory on multiple nodes as an explicit second experiment. This uses a different solver/resource boundary and should not be conflated with a greater number of simultaneously solved sweep points.

## Check all engineering outputs

Collect the Solution Profile, completed frequencies, converged adaptive passes, worst memory use and actual task distribution. Record CPU-core-hours, elapsed time, and complete output size for the same problem. Compare the specified S-parameters over the identical frequency list, including relevant minima, resonances, bandwidth and phase. Check field quantities relevant to the engineering project and enforce mesh/adaptive convergence criteria. A visual plot alone can conceal a missing frequency sample or a shifted narrow resonance.

Do not force an interpolating sweep in place of a discrete sweep merely because it completes faster: that changes the numerical problem and needs a separate accuracy gate. Likewise domain-decomposition settings change the supported analysis options; the [Ansys domain solution notes](https://ansyshelp.ansys.com/public/views/secured/electronics/v251/en/Subsystems/HFSS/Content/HFSS/SettingupHFSSandRunningDistributedMemorySolutions.htm) describe such constraints. A run that silently switches mode or skips frequencies is not comparable.

## Commit a capacity decision

Select the lowest-cost accepted layout meeting total sweep turnaround and memory headroom. If concurrent solve tasks approach the node's usable RAM, reduce concurrency rather than relying on swap and degrading all jobs. If a single solve fits but is inefficient across nodes, use the supported same-node profile unless a larger job class needs distributed memory. Before promoting configurations, repeat measurements on more than one representative design and observe queue and license wait separately from execution.

Return to the original named configuration if convergence, support or memory gates fail. Use the [NUMA memory placement test](/writing/test-hpc-solver-numa-first-touch-memory-placement/) for the CPU-memory layer and [mechanical sparse solver memory testing](/writing/ansys-mechanical-sparse-solver-memory/) for a separate engineering solver's capacity procedure.
