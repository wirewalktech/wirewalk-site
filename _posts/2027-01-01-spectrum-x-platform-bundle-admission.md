---
layout: post
title: "Qualify Spectrum-X platform bundles before mixing GPU generations"
seo_title: "Spectrum-X Compatibility Acceptance: Rubin and Blackwell Platform Bundles"
description: "Use platform-specific Spectrum-X validated configurations to qualify GPU fabric firmware, host networking and application libraries without mixing unsupported version rows."
summary: "A commissioning and procurement procedure for version-matched fabric stacks, platform-specific exceptions, runtime evidence and controlled rollout."
date: "2027-01-01T10:24:00-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/spectrum-x-platform-bundle-admission/
tags: [Spectrum-X, ConnectX, DOCA, NCCL, GPU clusters, Acceptance testing]
content_type: Technical guide
domain: High-speed networking
---

A single cluster may contain several accelerator node types, purchased at different times and attached to otherwise similar Ethernet fabrics. Publishing one generic "approved network software version" for every node is not a defensible release policy. The compatibility envelope is the platform-specific combination of switch software, firmware, host networking and communication libraries, not a list of independent minimum versions.

This is a documentation-based release acceptance design, not a report of commissioning or measured performance. The public [NVIDIA Spectrum-X validated solution stack](https://networking-docs.nvidia.com/software/spectrumx-solution-stack) was checked January 1, 2027. NVIDIA describes the listed configurations as combinations it has tested and endorses; no independent physical validation was performed for this article. The reference table can change and must be rechecked at procurement and maintenance.

## A version is not a universal upgrade

For example, the vendor's Vera Rubin NVL72 reference dated December 2026 (v3.1.0) lists DOCA Host 3.3.3-036000 and ConnectX-9 firmware 82.48.4238. The GB300 NVL72 v2.4.1 LTS Update 1 row instead specifies DOCA-Host 3.6.1-016000 and ConnectX-8 firmware 40.51.2014. Both rows list NCCL 2.32.6 and Cumulus 5.19.0, but treating those shared versions as evidence that the host packages or firmware are interchangeable would be a mistake. For B300, the documentation explicitly marks certain entries as platform package component overrides; those prerequisites are part of the row, not an optional optimization.

These are selected factual version identifiers from the vendor reference, not a comprehensive bill of materials. They are not permission to install one platform's package on another. Confirm which actual platform, NIC SKU and topology the supplier is delivering, then require the complete applicable support matrix and all footnotes. If shared switches, management services or support boundaries span generations, ask the supplier to confirm the precise mixed-generation topology in writing. Separate platform tables do not by themselves establish that every pair of endpoint versions is qualified together.

## Build a release inventory before staging

Require one row per named platform cohort, plus separate entries for fabric-wide dependencies. This compact schema is suitable for an internal acceptance register:

| Field | Engineering evidence |
| --- | --- |
| Hardware cohort | Approved platform, NIC and switch product/SKU, purchased topology and support envelope |
| Bundle identifier | Specific source matrix column, date, package manifest, applicability and exceptions |
| Effective endpoint state | Active firmware, host driver, RDMA userspace, OS kernel, approved boot image identity |
| Application execution state | Communication library actually used in each job image, graph of dependencies, version and image digest |
| Fabric state | Effective switch software, port role, plane assignment, physical routes, configuration revision |
| Release boundary | Qualified canary scope, support approval, test evidence, rollback prerequisites |

Record actual state and desired state separately. For each candidate release, identify the mismatch and its owning component. For an exception, collect the vendor-approved combination and approval reference, not merely a note that the job happened to run once. Record whether a change is staged for activation or already active.

Use only approved version inventory interfaces for that deployed release. In an authorized Linux canary allocation, package and library inventories can help distinguish installed versus used software. The following is a proposed read-only check, not an executed command transcript:

```bash
uname -r
cat /etc/os-release
# If this is a dynamically linked, trusted local test binary:
readelf -d /path/to/approved/all_reduce_perf | grep NEEDED
# On the exact loaded library file discovered by the approved job:
sha256sum /path/to/effective/libnccl.so
```

Replace the paths with the actual trusted files; do not hash guessed host paths and call that the runtime state. An ELF dependency lists a library name, not necessarily which local binary the loader selects. Static linking, plugins, containers and search paths can change what a job uses. Record the container digest and approved workload-side runtime version information, and reconcile with the installed inventory. Do not run untrusted binaries or publish private device serials, hostnames or package repository credentials.

## Stage the mixed-platform commissioning boundary

Start with a representative isolated canary of each hardware class. Keep the supported previous release available, and plan with the platform supplier for supported downgrade paths, compatibility windows and reboot or service restoration requirements. Do not assume rollback of every firmware component is possible.

Test the smallest useful configurations before scaling:

1. Single-node independent correctness and device discovery on each cohort. Confirm effective GPU/NIC locality and that the expected devices are present inside the allocation.
2. Intra-cohort inter-node communication on explicitly identified endpoints. Run the same collective size distribution, numerical validation and baseline settings for each cohort; measure job-level duration, rank spread and errors separately.
3. Cross-cohort tests only if vendor support and workload requirements explicitly permit that pairing. Confirm actual communication path, not just that a collective returned. Verify expected transport and absence of unexpected fallback using the site's approved logs and telemetry.
4. Representative concurrent workload tests, including checkpoint or storage traffic where the architecture shares infrastructure. Keep traffic profiles fixed across candidate and baseline and separately capture per-path congestion, errors and retry indications.
5. Rehearse an approved link or component failure on isolated test capacity and qualify recovery, job restart and unaffected peers. Never perform fault injection against production users merely to exercise this plan.

Declare pass criteria before testing, including correct results, no unexplained device mapping or transport changes, bounded repeatable completion latency at the target concurrency, and correct failure handling. Preserve all unrun and failed cases. A fast single collective does not establish the service envelope.

For physical port identity use the [multi-plane validation guide](/writing/spectrum-x-multiplane-ra21-setup-validation/), and compare the intended and actual congestion configuration using the [Spectrum-X parameter audit](/writing/spectrum-x-spcx-ecn-firmware-parameter-audit/). Those two articles use older documented release baselines; observe their method, not their version values, when commissioning this newer cohort. The [HPC acceptance planner](/guides/acceptance-release-planner/) allows upstream evidence and review dependencies to be retained rather than bypassed.

## Decide what to admit, not just what to install

Create explicit release classes in the scheduler or orchestration inventory so a node cannot be silently treated as another cohort after maintenance. Expand one qualified group at a time only after the control-plane and workload evidence is reviewed. Retain the old class for approved rollback, and block scheduling new work on an unqualified class until the relevant tests pass. For an unsupported mixed topology, a separate fabric domain or separate scheduling class may be preferable to an unverified software change; the decision depends on real workload placement, failure domains and support costs.

For procurement, tie staged payments and capacity acceptance to these evidence-bearing cohorts, not just a shipment milestone or a shared NCCL version. Re-check the complete vendor matrix before every material release. A vendor-validated combination is a useful starting point; your wiring, workloads, service goals and acceptance evidence determine when it is actually ready for use.
