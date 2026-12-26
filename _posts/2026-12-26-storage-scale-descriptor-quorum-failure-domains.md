---
layout: post
title: "Audit Storage Scale descriptor quorum against real failure domains"
seo_title: "IBM Storage Scale GPFS Failure Groups and File System Descriptor Quorum"
description: "Separate node quorum, file system descriptor quorum and data durability when planning resilient IBM Storage Scale deployments."
summary: "Two data replicas do not automatically imply a mounted filesystem after a rack failure. Test the placement of the control-plane descriptor too."
date: "2026-12-26T12:00:00-05:00"
category: Storage
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/storage-scale-descriptor-quorum-failure-domains/
tags: [IBM Storage Scale, GPFS, Failure Groups, Quorum, NSD]
content_type: Reference architecture
domain: Parallel storage
---

A Storage Scale filesystem can have redundant NSD servers, replicated data, and redundant network adapters yet become inaccessible when one infrastructure failure removes too many file system descriptor replicas. The failure model needs to identify exactly which control and data paths survive together.

This is an architecture and read-only evidence audit against IBM Storage Scale 5.2.3, not an instruction to pull power from a production cluster. It complements [fileset and quota troubleshooting](/writing/storage-scale-filesets-inodes-quota-troubleshooting/) and [GPFS client attachment](/writing/gpfs-client-cluster-remote-mount/). Storage Scale System appliances, ECE, shared SAN and stretch designs can require additional product-specific constraints.

## Keep three availability questions distinct

| Layer | Question |
| --- | --- |
| Node quorum | Can the cluster retain its authorized membership/quorum under a particular loss? |
| File system descriptor quorum | Does a majority of the current descriptor replicas for this filesystem remain available? |
| Data and metadata | Are the required data/metadata copies and accessible paths intact for the workload? |

IBM's [Storage Scale 5.2.3 Concepts, Planning, and Installation Guide](https://www.ibm.com/docs/en/STXKQY_5.2.3/pdf/scale_ins.pdf) (section “File system descriptor quorum”) explains that GPFS places descriptor replicas on a subset of disks, preferring distinct failure groups when available, and needs a majority of those replicas for filesystem operations. Placement and number can depend on the existing configuration and current disk state. Do not assume each declared group carries exactly one descriptor. Separately, [IBM's 5.2.3 Administration Guide](https://www.ibm.com/docs/en/STXKQY_5.2.3/pdf/scale_adm.pdf) describes quorum-node and tiebreaker-disk arrangements. These are different mechanisms.

Replicas may share a hidden physical dependency: controller, enclosure, cable route, NSD-serving network, power distribution or rack. If the configured group identifier ignores that dependency, the group scheme will not express the real failure boundary.

## Export current read-only evidence

From an authorized administrative node, substitute one known filesystem name. Restrict collected inventory to infrastructure operators; storage paths and identifiers can be sensitive. All commands below query state; they do not change the cluster. Confirm exact options in the locally installed IBM command reference if a different release is used.

```bash
: "${FS:?set the actual Storage Scale filesystem device name}"
mmlscluster
mmgetstate -a
mmlsfs "$FS" -r -R -m -M
mmlsnsd -f "$FS"
mmlsdisk "$FS" -L
```

The 5.2.3 planning guide includes an example where `mmlsdisk fs1 -L` displays disk remarks identifying descriptor holders and reports descriptor quorum counts. Capture the actual `desc` remarks, descriptor count and read/write quorum values, disk availability, failure group and storage pool for this filesystem. Do not infer descriptor placement from the default replication factors or NSD server counts.

For data/metadata, default and maximum replica policy from `mmlsfs` is not by itself proof that every allocated file has those copies, nor proof of recent repair completion. Review actual files and reported replication/recovery health using release-supported administration procedures. Confirm node quorum and any tiebreaker dependencies independently; do not modify quorum simply to match a spreadsheet.

## Walk loss events across layers

Use a dependency ledger with node, physical rack, power source, switch/SAN, controller, enclosure, NSD paths, disk identifier, configured group, data/metadata usage and observed descriptor presence. For each fault scenario eliminate *all* paths or disks that become inaccessible, not just a nominal group.

Consider a simplified hypothetical configuration with three descriptor replicas, two required for quorum. All replica disks are currently available:

| Descriptor placement | Failure A | Failure B |
| --- | --- | --- |
| Two replicas in physical rack A, one in B | Loss of A leaves 1/3: fails | Loss of B leaves 2/3: passes descriptor screen |
| One in A, one in B, one in independent C | Loss of A leaves 2/3: passes descriptor screen | Loss of B leaves 2/3: passes descriptor screen |

This is only the descriptor layer. The second layout still fails a total-service acceptance test if the surviving node quorum is lost, if required data/metadata is unavailable, or if control paths to the apparent independent rack depend on the failed equipment. IBM documents descriptor-only disks as a possible strategy in particular configurations. A descriptor-only disk does not store an additional copy of user data or file metadata.

Perform the same reasoning for shared UPS/panel loss, storage-controller maintenance, NSD serving paths and the approved second-failure assumption. Include the degraded maintenance state; a healthy-state diagram can conceal a risk during rebuild or upgrade.

## Acceptance and recovery rehearsal

Require a signed-off physical dependency map and real captured descriptor/quorum state. In a dedicated test system, exercise the approved loss and restoration scenarios under known representative writes and reads. Capture filesystem accessibility, application success, consistency checks, repair progress and time back to the documented protection level. Do not infer safe production fault commands from this design table.

Before changing any failure group, descriptor or cluster quorum settings, have the Storage Scale owner verify support for the installed edition and design, record current config, restore strategy, recovery dependencies, data protection and staged rollback plan. Never remove the remaining quorum member to test a mathematical corner case. If a live cluster reports a degraded state, stabilize it under the supported recovery procedure before proceeding with scheduled maintenance.

Acceptance is a statement about the particular failure and actual surviving workloads, not an assertion that two copies or a green dashboard make every failure survivable.

[More in the HPC engineering field library](/guides/engineering-field-library/#fabric-storage).
