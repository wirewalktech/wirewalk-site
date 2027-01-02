---
layout: post
title: Reject shared-inode checkpoint generations before HPC restart
seo_title: 'HPC Checkpoint Acceptance: Hard-Link Alias and Inode Checks'
description: Qualify checkpoint generation identity, independent copies and alias-aware mutation behavior before accepting a restart candidate.
summary: An executed local filesystem fixture shows identical hashes across a hard link and independent copy, then proves that writing through the alias modifies the original generation.
date: "2027-01-02T03:31:25-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-checkpoint-hardlink-alias-qualification/
tags: [HPC, Linux, Checkpoints, Hard links, Storage, Acceptance]
content_type: Technical guide
domain: HPC checkpoint and storage integrity
reference_topics: [storage, os-kernel, reliability, benchmarking]
---

A checkpoint catalog may show two generations, two directory entries and two identical digests. That is not proof of two independent mutable files. A staging optimization can replace a full copy with hard links while retaining the same visible file tree. A later process that opens one of those files for writing may modify the original checkpoint too. The resulting catalog can contain two apparently separate recovery candidates with the same newly corrupted bytes. This matters to AI training, molecular simulation and large scientific restart pipelines that retain a previous usable generation while constructing the next.

This is an inode-identity problem, not a blanket prohibition on hard links. When all linked file content is treated as immutable and every modification creates a new file, linking an unchanged immutable object may be an intentional storage design. The contract is different when unmodified files are later opened for in-place update or old generations are assumed to remain intact even while a new generation is being created. A catalog must decide which contract it promises.

The [Linux man-pages 6.20 link(2) manual](https://man7.org/linux/man-pages/man2/link.2.html) specifies that the new name refers to the same file. These names have equivalent standing; the kernel does not identify one as the master name from which all others are derived. The [inode(7) manual](https://man7.org/linux/man-pages/man7/inode.7.html) describes device ID, inode number and hard-link count, among other file attributes. The pair of device and inode identifies an object within the observed mounted filesystem context. Do not take an inode number alone from two independently mounted storage systems and assume it identifies a shared object.

## Separate identity, contents and recovery domains

A checkpoint manifest should record generation, format version, object path, expected size and selected content digest. For storage acceptance, separately record the local observed device/inode pair and link count of regular files under that manifest. Note the collection context: filesystem, mount, host and observation time. These observations are diagnostic evidence, not a permanent global object identifier. When a system replaces or recreates an object, inode numbers may eventually be reused.

A matching digest proves equality of the bytes read for the selected digest computation; it does not prove that the data has separate write ownership. Conversely, different inodes do not establish independent failure domains. Two separate files can still occupy the same storage device, share a snapshot backing store or depend on the same array. Copy-on-write sharing is different from a hard link because independent inodes can preserve separate logical file modifications; see the [reflink capacity guide](/writing/hpc-checkpoint-reflink-cow-capacity-qualification/) for the separate allocation-headroom question. Two copies on disk also do not automatically constitute a complete application restart test.

Define the expected policy for each file class. For mutable state whose future contents vary by generation, the simplest admission rule is that no accepted current object may share its inode identity with a mutable retained previous object under the same audited filesystem view. For immutable content, require explicit declaration, write prohibition according to the application design and independently tested mutation behavior. Include manifests and sidecar index files in the policy: a checkpoint whose tensor shards remain unchanged can still become unusable if a linked optimizer index is overwritten.

| Observation | Interpretation |
| --- | --- |
| Same digest, different device/inode pair | Bytes matched at observation, logical identities differ |
| Same device/inode under multiple paths | Paths refer to the same underlying observed inode |
| Link count exceeds the audited path count | Additional links may exist outside the selected tree |
| Separate logical files | No proof of independent storage failure domain |
| Previous generation restored and evaluated | Recovery procedure has evidence only for the tested workload and version |

The link count does not reveal the names of all links. A catalog scan confined to one project directory cannot assert that it has identified every other path in the filesystem. Confirm permissions and tenancy boundaries, and avoid searching unrelated project directories merely to complete an acceptance test. Reject or quarantine a purportedly isolated mutable checkpoint whose link count contradicts the approved policy.

## Local negative and positive controls

This fixture was run on Linux 6.18.64 using Python 3.12.16 and the [Python 3.12 OS interface](https://docs.python.org/3.12/library/os.html). It creates three paths in a temporary directory on the same local filesystem: a first-generation file, its hard link, and an independent destination copied with shutil. All start with equal content. The script then writes one byte through the linked alias. The original file changes because both paths reference the same object, while the independent destination's digest remains intact. Finally it removes the alias and verifies that removing a name does not undo the earlier write.

Save as aliases.py. Run only against the disposable local fixture. Do not use already accepted checkpoint files as mutable controls. The test deliberately exercises corruption of synthetic bytes, not of scientific state; no parallel storage, GPU, network or storage performance measurements are involved.

```python
import hashlib
import os
import shutil
import tempfile
from pathlib import Path

def identity(p):
    st = p.stat()
    return (st.st_dev, st.st_ino)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    first = root / "g1.bin"
    alias = root / "g2-alias.bin"
    copy = root / "g2-copy.bin"
    first.write_bytes(b"A" * 4096)
    original = digest(first)
    os.link(first, alias)
    shutil.copyfile(first, copy)
    assert identity(first) == identity(alias)
    assert first.stat().st_nlink == 2
    assert identity(first) != identity(copy)
    assert digest(copy) == original == digest(alias)
    print("hard link shares identity:", identity(first) == identity(alias))
    print("original link count:", first.stat().st_nlink)
    print("independent copy shares identity:", identity(first) == identity(copy))
    print("all initial digests match:", digest(copy) == original == digest(alias))
    with alias.open("r+b") as writer:
        writer.write(b"Z")
    assert digest(first) != original
    assert digest(copy) == original
    print("alias write changed original:", digest(first) != original)
    print("independent copy retained original:", digest(copy) == original)
    alias.unlink()
    assert first.stat().st_nlink == 1
    print("remaining original link count:", first.stat().st_nlink)
    print("unlink repaired original bytes:", digest(first) == original)
```

```console
$ python aliases.py
hard link shares identity: True
original link count: 2
independent copy shares identity: False
all initial digests match: True
alias write changed original: True
independent copy retained original: True
remaining original link count: 1
unlink repaired original bytes: False
```

The independent copy retained the original digest for this write experiment. The hard-linked file did not. The link count returned to one after unlinking the alias, but the original bytes did not return. This matters when repairing an incident: removing a mistaken link addresses one source of future aliasing but cannot recover historical bytes that were already modified. Retain a separately verified recovery candidate and its generation metadata.

## Qualify the actual checkpoint pipeline

Choose a small, restartable workload and two disposable checkpoint generations in an isolated scratch namespace on the target filesystem. Record the actual filesystem client and service versions, application build, checkpoint format and mount context. Execute the supported checkpoint and restart path to produce a baseline. Do not infer checkpoint file roles from filename extensions alone; use application documentation and the workload's known output structure.

Generate an inventory of both trees after writers have stopped and publication is complete. Record regular-file sizes, digests, device/inode identities and hard-link counts. A simple walk is adequate for a frozen trusted directory, but an active concurrent writer can race validation. Exclude or separately account for symlinks and foreign mount traversal; follow the [rooted checkpoint path qualification](/writing/hpc-checkpoint-rooted-path-resolution-qualification/) for a different part of the safe discovery contract. An inventory alone is not a strategy for safely opening adversarial or concurrently renamed paths. Use the site's validated directory traversal and publication mechanisms.

Evaluate identity groups against the documented immutable or mutable policy. If a file must be independently writable, reject coincident inode identities among accepted generations on the same observed filesystem. Do not merely compare relative names: deduplicators or copy procedures can create aliases across different names and directory levels. Conversely, a log file that legitimately maintains several names may have a different retention policy; classify it rather than imposing a universal link-count rule on every object in the namespace.

For the positive control, retain the previous generation's expected digest manifest and restart result. Create the next generation using the documented application workflow and compare both identities and bytes. Then execute the legitimate next-generation write sequence using disposable data. The previous generation's retained immutable bytes must still match. Restart both generations and compare correctness with an application-specific criterion, such as energy continuity, solver residuals at a chosen restart step, or the selected training checkpoint state contract. Do not rely exclusively on digest comparisons of files with formats whose supported restart path performs conversion or reformatting.

For the negative control, intentionally introduce one hard link into a disposable staging tree at a location whose policy requires independent mutability. Validate that the acceptance process detects the alias before a writer is allowed to run. If execution reaches publication, stop: an operator checking the path count manually is not an adequate replacement for a failed gate. Record the negative control and distinguish the inventory problem from storage performance, capacity or underlying replication.

## Decision and recovery boundary

Accept the pipeline only when identity policy and retained-generation correctness both pass, and when the same test succeeds with the site's actual copy and publication process. If operators deliberately optimize immutable object reuse, document that contract per object class and test write denial or create-new-generation replacement. An inode link count of one observed today does not prove that a hard link cannot be added tomorrow, nor that a write already performed was harmless. Treat writer permissions, publication freeze and generation lifecycle as separate controls.

During rollback, stop the isolated candidate publication, quarantine the two candidate manifests and retain all known surviving data. Do not unlink arbitrary aliases, truncate files or modify a potentially shared generation while diagnosing it. Restore from a separately verified copy or supported immutable snapshot and demonstrate an application restart before re-admitting the checkpoint. If evidence only shows the identity negative control under a local filesystem, classify it as such; no failure-domain independence, parallel filesystem crash durability or throughput result has been established by this fixture.
