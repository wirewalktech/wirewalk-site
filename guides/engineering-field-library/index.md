---
layout: resource
title: "HPC Engineering Field Library"
seo_title: "HPC Engineering Field Library: GPU, Fabric, Storage, Slurm and Scientific Computing"
description: "Practical HPC and AI engineering guides on accelerator operations, high-speed networking, parallel storage, scientific workloads, cluster procurement and reproducible acceptance."
nav_section: guides
eyebrow: HPC & AI infrastructure
permalink: /guides/engineering-field-library/
---

Use this collection to choose commissioning checks, diagnose workload constraints or design a defensible acceptance test. The guides distinguish documented procedures, worked planning models and actual local execution; none claim a physical cluster was tested without evidence.

**[HPC application testing and optimization](/applications/)** — find software-specific guides for engineering solvers, numerical and statistical libraries, scientific applications, and CPU/GPU architecture.

## GPU, accelerator and inference engineering
{: #gpu-accelerators}

- **[Qualify AMD ROCm and RCCL as a collective release unit](/writing/amd-rccl-collective-release-qualification/).** Pin the AMD accelerator stack, prove local and cross-node collective correctness, and narrow regressions before changing transport settings.
- **[Diagnose GPU clock drops with event reasons and time alignment](/writing/gpu-clock-event-triage/).** Use clock-event deltas and workload timing to determine whether a GPU frequency change is a fault, policy or expected behavior.
- **[Prove GPU rank affinity inside the allocation](/writing/gpu-rank-affinity-contract/).** Check the job's actual CUDA view, CPU affinity and physical GPU identifiers before interpreting distributed performance.
- **[Dedicated GPUs, MIG and time slicing: define a capacity contract](/writing/kubernetes-gpu-sharing-capacity-contract/).** Advertised shared-GPU resources are admission slots, not necessarily independent devices or proportionate compute capacity.
- **[Diagnose PyTorch GPU out-of-memory failures without guessing](/writing/pytorch-gpu-allocator-oom-forensics/).** Use phase-scoped allocator measurements, driver observations and bounded replay to find which GPU memory limit a workload actually reaches.
- **[Qualify PyTorch checkpoints across different GPU counts](/writing/pytorch-reshard-checkpoint-portability/).** A checkpoint that loads after GPU loss is not yet a scientifically valid training restart. Test model, optimizer and data progression together.
- **[Qualify a quantized model before promoting the serving release](/writing/quantized-model-release-acceptance/).** Smaller model files and faster throughput count only after the candidate preserves the required model behavior.
- **[Measure prefix-cache residency under inference churn](/writing/vllm-prefix-cache-residency-acceptance/).** A warm-prefix demonstration is not evidence that cache reuse survives realistic model-serving traffic.

## High-speed fabrics and parallel storage
{: #fabric-storage}

- **[Use Darshan DXT to find I/O tail latency hidden by aggregate bandwidth](/writing/darshan-dxt-storage-tail-latency/).** A fast aggregate bandwidth score can coexist with one rank repeatedly holding up the next collective. Trace the application's actual I/O calls.
- **[Diagnose ECMP hash polarization on a GPU leaf-spine fabric](/writing/ecmp-hash-entropy-gpu-fabrics/).** A balanced topology does not imply balanced job traffic. Compare the routed path set, offered flow population and per-uplink deltas.
- **[Plan Lustre OST headroom and drain capacity before a target fills](/writing/lustre-ost-headroom-drain-planning/).** A nearly full object storage target can stop an existing file from growing even if the filesystem still looks spacious in aggregate.
- **[Find a crossed NCCL rail before blaming collective algorithms](/writing/nccl-physical-rail-identity-audit/).** An adapter named mlx5_0 is not necessarily rail zero on every host. Reconcile actual cable endpoints and isolated canary traffic.
- **[Validate the pNFS data path for HPC and AI datasets](/writing/nfs-pnfs-data-path-validation-for-hpc/).** A layout can move data access away from the metadata service; multiple socket connections alone do not establish that it happened.
- **[Qualify GPU fabric optics with FEC, not just link-up status](/writing/qualify-gpu-fabric-optics-with-fec/).** Distinguish a live link from a healthy link by recording optical and coding-layer evidence at both ends under controlled traffic.

- **[GPU fabric optical power envelope planning audit](/guides/optical-envelope-audit/).** Screen both low and high average receive-power limits for planned passive lanes, preserving unresolved component loss evidence.
- **[Validate RoCEv2 GID, VLAN and MTU selection before load testing](/writing/rocev2-gid-vlan-mtu-validation/).** Resolve the intended RDMA session identity first; a successful ping or healthy PFC counters cannot prove it selected the right interface.
- **[Audit Storage Scale descriptor quorum against real failure domains](/writing/storage-scale-descriptor-quorum-failure-domains/).** Two data replicas do not automatically imply a mounted filesystem after a rack failure. Test the placement of the control-plane descriptor too.

- **[Qualify platform-specific Spectrum-X bundles](/writing/spectrum-x-platform-bundle-admission/).** Compare the complete supported release matrix for each hardware cohort instead of mixing packages across generations.
- **[Prove BeeGFS file placement](/writing/beegfs-storage-pool-placement-inheritance/).** Distinguish directory policy, file-level stripe inheritance and a rename that leaves the original placement intact.

- **[Qualify RDMA object headroom](/writing/hpc-rdma-object-quota-admission/).** Distinguish HCA handle/object quotas from link failures and verify teardown across repeated launches.
- **[Separate block queue backlog from checkpoint completion](/writing/hpc-block-queue-checkpoint-tail-qualification/).** Compare reset-aware queue and completion metrics at the correct storage layer.

## Slurm, research software and scientific workloads
{: #scientific-workloads}

- **[Qualify GROMACS PME offload before dedicating another GPU](/writing/gromacs-pme-offload-rank-gpu-qualification/).** Use the startup mapping, PME and nonbonded timing, accepted trajectory and total GPU-hours to decide whether dedicating an accelerator to long-range electrostatics pays off.
- **[Benchmark LAMMPS GPU rank sharing, not only one rank per GPU](/writing/lammps-gpu-package-rank-sharing-workload-benchmark/).** Test the number of MPI ranks sharing each accelerator with the actual LAMMPS force field and scientific acceptance criteria.
- **[Choose OpenFOAM decomposition and I/O by completed CFD workload](/writing/openfoam-domain-decomposition-io-acceptance/).** Separate mesh partition efficiency, solver scaling and parallel file-handling cost before buying CPU cores or tuning the filesystem for CFD.
- **[Prove OpenMP thread placement inside a scientific batch allocation](/writing/openmp-thread-placement-oversubscription-acceptance/).** Measure the thread team, assigned CPU places and actual execution CPU before tuning scientific kernels or buying additional cores.
- **[Audit Slurm Fair Tree before changing research allocation priorities](/writing/slurm-fair-tree-allocation-decay-review/).** Separate entitlement shares, decayed resource consumption, job priority and queue outcomes before administrators adjust Slurm fair-share policy.
- **[Qualify heterogeneous Slurm jobs before coupling CPU and GPU stages](/writing/slurm-heterogeneous-job-component-placement/).** Verify concurrent resource admission, explicit component selection and failure behavior before putting coupled CPU/GPU scientific applications into one Slurm allocation.
- **[Reconcile Slurm license reservations with the solver's actual token demand](/writing/slurm-license-token-admission-reconciliation/).** Keep finite token capacity, actual license demand and solver success aligned so that licensed HPC jobs do not waste expensive compute allocations.
- **[Qualify Spack lockfiles and binary caches across HPC node generations](/writing/spack-lockfiles-cpu-target-buildcache-qualification/).** Treat the locked dependency graph, concrete machine target and external runtime compatibility as separate acceptance gates for research software.

- **[Qualify Linux task-count headroom](/writing/hpc-task-limit-launch-headroom-acceptance/).** Check hierarchical task limits before escalating MPI rank and thread counts.
- **[Qualify CPU frequency policy boundaries](/writing/hpc-cpufreq-policy-placement-qualification/).** Check shared CPU frequency domains and per-result performance before changing tuning.

## Cluster procurement, architecture and acceptance
{: #acceptance}

- **[HPC acceptance scope coverage gate](/guides/acceptance-scope-coverage/).** Audit exact workload, cohort, scenario and revision coverage before interpreting acceptance results.

- **[HPC paired performance margin gate](/guides/paired-performance-margin-gate/).** Audit a predeclared slowdown threshold across independently sampled, matched benchmark blocks with explicit failed-result and tie handling.

- **[Audit simultaneous I/O demand](/guides/io-demand-envelope/).** Check a complete synchronized job cohort against declared directional byte and metadata rate caps without confusing concurrent and independent peaks.
- **[Audit checkpoint capacity and retention](/guides/checkpoint-capacity-envelope/).** Model simultaneous generation reservations, failed writes and retention gaps rather than sizing by final checkpoint bytes.

- **[HPC accepted-result tariff audit](/guides/accepted-result-tariff-audit/).** Compare fixed per-allocation tariffs on one complete accepted scientific cohort, including rounded quanta, failed attempts, duplicates and fixed charges.

- **[Overlapping failure-domain placement audit](/guides/overlapping-domain-placement-audit/).** Screen simultaneous same-pool HPC job capacity against explicitly mapped overlapping power, fabric and other dependency losses.

- **[HPC acceptance release planner](/guides/acceptance-release-planner/).** Download an offline dependency and evidence gate planner to keep failed, unreviewed and unrun prerequisites from silently releasing downstream HPC capacity.

- **[Deliver an HPC acceptance evidence manifest that survives a firmware change](/writing/deliver-hpc-acceptance-evidence-manifest/).** Keep evidence tied to the exact accepted node, image, firmware and workload rather than a folder of detached test logs.
- **[Model GPU-hour costs using provisioned, eligible and accepted hours](/writing/model-hpc-gpu-hour-cost-denominators/).** Understand why cheap provisioned GPU hours can become expensive usable capacity without pretending all allocated work produces value.
- **[Observe both cooling boundaries in a hybrid-cooled GPU rack](/writing/observe-liquid-cooled-gpu-rack-boundaries/).** Use synchronized facility and IT evidence to distinguish thermal headroom from workload or telemetry problems.
- **[Plan GPU fleet acceptance sampling without hiding defective nodes](/writing/plan-gpu-fleet-acceptance-sampling/).** Use exact sampling arithmetic for expensive tests without treating a clean sample as proof that every GPU node is healthy.
- **[Size HPC capacity by surviving failure domains, not spare GPU totals](/writing/size-hpc-capacity-by-failure-domain/).** Make the largest eligible job and simultaneous group count visible in normal and degraded cluster states.
- **[Benchmark evidence integrity](/guides/benchmark-evidence-integrity/).** Verify explicit file inventories after transferring HPC logs, inputs and results without pretending checksums prove a benchmark ran.

- **[HPC admission timestamp audit](/guides/admission-timestamp-audit/).** Audit external release-to-acceptance clocks and make pending, rejected and missing work visible before comparing scheduler policies.

- **[HPC ensemble deadline and license capacity planner](/guides/ensemble-deadline-planner/).** Model the simultaneous resource and license limits, bounded retries and fixed-wave campaign window before committing scientific capacity.

- **[Strong-scaling allocation gate](/guides/strong-scaling-gate/).** Download an offline matched-run decision screen with a synthetic register and explicit failed-run handling.
- **[Use blocked A/B pairs to avoid misleading HPC benchmark gains](/writing/test-hpc-benchmarks-with-blocked-pairs/).** Reduce confounding from rack choice, cache state and time of day when comparing two HPC software configurations.

- **[HPC mixed-job placement feasibility gate](/guides/mixed-job-placement-gate/).** Test mixed-width simultaneous whole-node jobs across qualified disjoint pools using bounded exact search.

- **[HPC failure probability confidence gate](/guides/failure-risk-gate/).** Plan fixed reliability trial counts and evaluate conditional failure-probability limits across predeclared workload strata.

[All articles](/writing/) · [Problem-based guides](/guides/) · [Wirewalk Signal](/signal/)


- **[HPC checkpoint retention dependency audit](/guides/checkpoint-retention-dependency-audit/).** Audit shared restore dependencies and retirement conflicts using a bounded offline graph; no deletion or storage access.

- **[HPC fabric route capacity audit](/guides/fabric-route-capacity-audit/).** Test explicit routed workload demands against reviewed directional link budgets in normal and degraded states; flag missing demand and unavailable paths.

- **[Scientific partition ownership and halo audit](/guides/partition-ownership-audit/).** Check exact output interval ownership and clipped finite input neighborhoods before qualifying distributed scientific results.

- **[HPC workflow critical path and deadline audit](/guides/workflow-critical-path-audit/).** Screen declared workflow durations and dependencies for a deadline hold before modeling finite capacity.

- **[HPC cross-clock timing uncertainty audit](/guides/clock-interval-audit/).** Classify declared latency bounds without assuming that clocks agree or that an ambiguous observation passes.

- **[HPC sharded latency bound audit](/guides/sharded-latency-bound-audit/).** Bound pooled observed-success quantiles and offered deadline success without interpolating heterogeneous histogram bins or discarding unresolved offers.


- **[HPC spare compatibility and service-case audit](/guides/spare-compatibility-audit/).** Verify one-to-one spare assignment in each declared concurrent replacement scenario, including unknown stock and compatibility.
