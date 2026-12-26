---
layout: post
title: "Plan Lustre OST headroom and drain capacity before a target fills"
seo_title: "Lustre OST Full: Capacity Imbalance, Stripe Placement and Drain Planning"
description: "A read-only Lustre triage and maintenance worksheet that distinguishes raw filesystem capacity from writable per-target, per-pool headroom."
summary: "A nearly full object storage target can stop an existing file from growing even if the filesystem still looks spacious in aggregate."
date: "2026-12-26T12:00:00-05:00"
category: Storage
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/lustre-ost-headroom-drain-planning/
tags: [Lustre, OST, Parallel Storage, Capacity, HPC Operations]
content_type: Technical guide
domain: Parallel storage
---

A global free-space percentage is a poor reason to defer an object storage target (OST) intervention. A Lustre file has an existing layout: extending it may need available space on particular targets, not just somewhere else in the filesystem. A large AI checkpoint or scientific output can therefore fail while aggregate capacity still looks comfortable. Capacity operations must account for actual allocation eligibility and affected existing objects.

The Lustre project [Handling Full OSTs](https://wiki.lustre.org/Handling_Full_OSTs) documents this failure mode and acknowledges that new targets, explicit stripe choices and very large files can contribute to imbalance. Its historical thresholds are not acceptance limits for every release or workload. This runbook focuses on diagnosing and budgeting a storage intervention, rather than recommending stripe widths; see [Lustre file striping](/writing/lustre-striping-ai-hpc-workloads/).

## Observe the target, not just the filesystem

From an authorized client, identify the actual mount and its Lustre client version, then record per-target space and inode statistics. The queries below are read-only; substitute a known mount and one affected file. If you have permission to inspect its parent directory defaults, capture those too. Do not recursively scan a live multi-petabyte tree.

```bash
: "${LUSTRE_MOUNT:?set the intended Lustre mount}"
: "${AFFECTED_FILE:?set a known authorized file}"
lfs --version
findmnt --target "$LUSTRE_MOUNT"
lfs df -h "$LUSTRE_MOUNT"
lfs df -i "$LUSTRE_MOUNT"
lfs getstripe "$AFFECTED_FILE"
```

The project [lfs getstripe reference](https://lustre.software/repos/master/?path=Documentation%2Fman1%2Flfs-getstripe.1) documents layout information, including target objects and stripe parameters. The upstream branch can differ from your installed release; verify the installed man pages and supported syntax. Composite or mirrored layouts have component-level placement; do not reduce these to a single first-target index.

Record target state, byte availability, inode availability, pool membership, server ownership and whether new allocations are eligible. Distinguish a target at capacity from a disabled or unavailable target, target-level inode exhaustion, user/project quota, or failures on a metadata target. A single apparent ENOSPC condition does not establish which resource failed.

## Calculate a conservative maintenance budget

A drain budget is a necessary screen, not proof of successful migration. Choose an intended receiver set constrained by pools, storage tiers, layout and current availability. Work in consistent units and define the floor you must preserve on each destination. Subtract expected growth and already reserved capacity. Apply a safety factor to the intended bytes moved, informed by actual allocated blocks, sparse layouts, replication policy and whether the migration implementation temporarily needs both versions.

Consider this hypothetical arithmetic in TiB, not storage measured on a cluster:

| Destination | Available | Required remaining floor | Expected growth/reserved | Usable drain budget |
| --- | ---: | ---: | ---: | ---: |
| OST A | 9 | 3 | 1 | 5 |
| OST B | 8 | 3 | 2 | 3 |
| OST C | 6 | 2 | 1 | 3 |
| Total | 23 | 8 | 4 | 11 |

If the drain requires an estimated 10 TiB plus an approved 20% planning reserve, the necessary headroom is 12 TiB. The current receiver set falls short even though raw available capacity totals 23 TiB. Expand eligible capacity or reduce the movement scope before starting. Recompute from fresh observed allocation after every stage. Pool rules and individual layout placement may still make a nominally sufficient aggregate budget infeasible.

## Identify bounded candidate files

Work with the owners of selected job directories. Use the installed Lustre client manual for `lfs find` target filters, and begin with a narrow, approved directory and listing-only request. Do not pipe an automatic discovery list directly into a migration command. Preserve relevant file identities, layouts, sizes, ownership and ACL requirements. File age does not establish that nobody holds it open or is writing to it.

Files with active writers, incomplete scientific output, application constraints or disputed ownership are not ordinary relocation candidates. Determine whether the procedure for the installed release supports the needed locking, layout preservation and space behavior. The project's [migration utility reference](https://lustre.software/repos/master/?path=Documentation%2Fman1%2Flfs_migrate.1) is useful background but is an upstream branch, not authority for arbitrary installed versions. In particular, scripts and native migration commands have distinct options and implementation histories.

## Plan staged movement and verify

For an approved maintenance window, start with a small set of quiesced files in a dedicated test directory. Before moving anything, preserve the layout, allocated blocks, expected data checks and access semantics. Use the release-supported migration procedure under the storage owner's change plan; no mutation commands are necessary for the initial assessment. A migration plan needs a rollback path or known restorable source, and an explicit answer about what happens if temporary space runs out.

After each stage compare target and pool availability, file integrity/permissions and representative application reads and writes. Stop on increasing errors, unexpected layout changes, capacity floor breach or unresolved file ownership. Check live allocator behavior separately from relocation: preventing new allocation is not equivalent to evacuating existing objects. If adding or re-enabling a destination, verify the intended eligibility and policy before resuming new jobs.

The deliverable to the HPC scheduler owner is the number of jobs and output paths exposed to affected targets, the constrained remaining capacity, the staged action budget and validation status—not a single percentage from a global dashboard. Do not remove or decommission a target until storage administration has explicitly confirmed the expected object state and satisfied the release-specific procedure.

[More in the HPC engineering field library](/guides/engineering-field-library/#fabric-storage).
