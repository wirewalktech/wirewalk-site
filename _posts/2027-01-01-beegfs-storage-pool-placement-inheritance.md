---
layout: post
title: "Validate BeeGFS storage pool placement before tiering HPC scratch"
seo_title: "BeeGFS 8.1 Storage Pools: Stripe Placement and Inheritance Tests"
description: "Test BeeGFS 8.1 stripe inheritance, actual file targets, moved files and pool migration preconditions before separating HPC checkpoint and archive tiers."
summary: "An acceptance procedure for proving file placement and its lifecycle rather than trusting a directory's configured storage pool."
date: "2027-01-01T10:23:00-05:00"
category: Storage
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/beegfs-storage-pool-placement-inheritance/
tags: [HPC, BeeGFS, Parallel storage, Data placement, Acceptance testing]
content_type: Technical guide
domain: Storage and data
---

An HPC filesystem can expose one namespace while serving storage tiers with different media, bandwidth and recovery characteristics. A directory named `fast-checkpoints` does not guarantee that every existing file underneath it resides on the fast media. This matters when a workflow stages a checkpoint elsewhere and renames it into that directory, or when a storage team changes the directory's placement policy while jobs are already running.

**Evidence and version:** This proposed acceptance procedure uses the [BeeGFS 8.1.0 storage-pool documentation](https://doc.beegfs.io/8.1/advanced_topics/storage_pools.html), checked January 1, 2027. No BeeGFS hardware, migration, or throughput test was performed. Use the matching CLI for the installed release; the commands here are the BeeGFS 8.1 command family, not legacy beegfs-ctl syntax.

## Describe the tier contract

A BeeGFS storage pool limits which storage targets or buddy groups may hold file data. Capacity pools, in contrast, help balance free space within a storage pool. A capacity-pool report is not a substitute for the storage-pool membership map. The storage-pool policy also does not designate the metadata server for the file.

The 8.1 reference distinguishes the directory policy for future allocations from the stripe pattern stored in each existing file. Moving a file within the same filesystem preserves its placement; creating a new file in a destination directory normally follows the destination's stripe defaults. A rename-based publication protocol can therefore expose the right filename but the wrong storage tier.

| Intent | Evidence to retain |
| --- | --- |
| Fast checkpoint writes | Pool identity and real target/buddy assignment for newly created files |
| Slower retention storage | New files use only the allowed retention pool |
| Move a completed checkpoint | The existing file's stripe/pool metadata, not the path name |
| Existing data re-tiering | Completed migration or a verified copy workflow, not a directory-policy change |
| Redundancy | Intended mirroring and physical target/host failure domains |

Do not promise a stripe width larger than the available eligible targets (or buddy groups, as appropriate to the pattern) solely because the requested pattern has that width. The documentation illustrates a pool with fewer usable targets than the configured stripe count.

## Read-only inventory

On an approved BeeGFS 8.1 client with the authorized management CLI configured, inspect the real pool map. Use only a disposable test path for the later write tests. Protect target and server names in any public evidence.

```bash
beegfs pool list
beegfs target list
beegfs entry info "$TESTROOT"
beegfs entry set --help
```

The help action does not change a policy. Record the pool IDs, aliases, member targets, buddy groups, the target membership in each pool and the actual devices behind those targets. Record the inherited stripe defaults for the planned test directory. Capacity, existing rebalance/recovery activity, directory access rights and workload impact must be reviewed in advance. If the operator needs the management-side `sysAllowUserSetPattern` setting for unprivileged changes, have the owner confirm its suitability; never broaden permissions simply to run this canary.

## Prove creation, rename and copy as different operations

The following test uses two **existing** owner-approved lab pools, dedicated writable scratch and bounded files. Before executing, confirm `TESTROOT` is the authorized BeeGFS test directory and `FAST_POOL` and `ARCHIVE_POOL` identify different, nonempty pools. Retain the temporary directory path for cleanup. Do not create, assign or remove global pool membership or run migrations.

```bash
set -eu
: "${TESTROOT:?approved lab path required}"
: "${FAST_POOL:?approved pool alias required}"
: "${ARCHIVE_POOL:?approved pool alias required}"
test "$FAST_POOL" != "$ARCHIVE_POOL"
case_dir=$(mktemp -d "$TESTROOT/pool-check.XXXXXXXX")
printf 'Test directory: %s\n' "$case_dir"
mkdir "$case_dir/fast" "$case_dir/archive"
beegfs entry set --pool="$FAST_POOL" "$case_dir/fast"
beegfs entry set --pool="$ARCHIVE_POOL" "$case_dir/archive"
python3 - "$case_dir/fast/original" <<'PY'
import pathlib, sys
with pathlib.Path(sys.argv[1]).open('xb') as f:
    for i in range(1024):
        f.write(i.to_bytes(4, 'little') * 256)
PY
sha256sum "$case_dir/fast/original"
beegfs entry info "$case_dir/fast/original"
mv "$case_dir/fast/original" "$case_dir/archive/renamed"
beegfs entry info "$case_dir/archive/renamed"
cp --reflink=never "$case_dir/archive/renamed" "$case_dir/archive/copied"
beegfs entry info "$case_dir/archive/copied"
cmp "$case_dir/archive/renamed" "$case_dir/archive/copied"
sha256sum "$case_dir/archive/renamed" "$case_dir/archive/copied"
```

The test creates a 1 MiB reference record, not a bandwidth benchmark. The `mv` must be a normal intra-filesystem rename; a cross-filesystem copy/delete is a different operation. The expected metadata is that the original and its renamed identity retain the fast pool, while the new copied file uses the archive pool. Verify target/group membership independently against the inventory; compare the recorded pre-rename digest as well as the two current digests. **Do not accept wrong pool placement merely because the digest matches.** Preserve the directory until the evidence is captured and the owner approves cleanup.

Repeat the same test when switching the policy on an owned disposable directory after a file has already been written. Verify old versus subsequently created files independently.

## Make performance and migration decisions using explicit gates

After placement passes, compare the actual application checkpoint payload in separate approved directories. Use a fixed dataset, writer count, concurrency, synchronization strategy, bytes completed and competing load. Capture realized stripe patterns, write and close durations, read-back correctness, space use, and workload restart time. Cold and warm access are different test classes; do not drop caches on shared production systems. Compare across several independent runs and report failures as well as timing distributions.

A pool retirement is a separate planned operation. The documentation cautions that deleting a pool does not rewrite references to its ID and can leave directories unable to create new files. The migration selectors also use the current targets/groups rather than necessarily the originally recorded pool ID. Review current target membership, file layout, directory defaults, destination capacity and buddy-group compatibility before approving any migration. Keep a recoverable verified copy until application restart and namespace integrity are accepted; do not improvise pool deletion as rollback.

The release gate is no misplaced newly created files, exact byte identity, a verified publication method matching the application's rename/copy behavior, and the agreed performance and resilience thresholds. If placement fails, stop the tier rollout; restore only approved disposable directory policy, retain the file inventory, and re-run the canary after the owner resolves the configuration. These results do not establish failure tolerance of a storage pool.

## References and related guides

- [BeeGFS 8.1 storage pools, inheritance, migration and caveats](https://doc.beegfs.io/8.1/advanced_topics/storage_pools.html).
- [BeeGFS buddy-mirroring recovery acceptance](/writing/beegfs-buddy-mirroring-resync-recovery/).
- [IOR and mdtest for parallel storage](/writing/ior-mdtest-parallel-storage/).
- [Distributed AI checkpoint storage restart testing](/writing/distributed-ai-checkpoint-storage-restart-testing/).
- [Infrastructure guides](/infrastructure/).

Related engineering method: [Qualify BeeGFS pool quota accounting before checkpoint deployment](/writing/beegfs-pool-quota-accounting-qualification/).
