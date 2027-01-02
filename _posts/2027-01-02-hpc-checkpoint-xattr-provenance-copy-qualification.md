---
layout: post
title: Verify checkpoint provenance attributes across HPC staging copies
seo_title: 'HPC Checkpoint Copy Acceptance: Linux Extended Attributes'
description: Detect missing or stale allowlisted generation metadata even when the copied checkpoint payload has an identical SHA-256 digest.
summary: A native Python copy fixture compares content-only copies and best-effort metadata copies, with a deliberate stale-generation rejection.
date: "2027-01-02T02:33:32-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-checkpoint-xattr-provenance-copy-qualification/
tags: [HPC, Storage, Checkpoint, Extended attributes, Scientific provenance, Integrity]
content_type: Technical guide
domain: HPC storage and recovery
reference_topics: [storage, os-kernel, reliability, benchmarking]
---

The path from an HPC compute node to parallel storage may include a scratch file, a staging worker and a subsequent restoration copy. An operator often validates such a transfer using a digest over the payload bytes. That is necessary when the contract promises bit-for-bit replication, but it may omit important metadata. A site-managed pipeline may depend on an application-defined generation identifier or schema reference stored as an extended attribute. If the destination copy lacks that value or carries a stale attribute from a reused path, the payload checksum alone says nothing about the metadata.

This guide tests preservation of an explicitly approved, synthetic application provenance attribute on a regular Linux file. It does not imply that a particular solver uses extended attributes for restart or that adding them is necessary. If a portable scientific manifest already carries all required metadata, keep that manifest authoritative and review portability before extending the contract. Do not reinterpret Linux security labels, POSIX access control information or filesystem-specific attributes as portable scientific payload metadata.

The [Linux man-pages 6.20 xattr(7) documentation](https://man7.org/linux/man-pages/man7/xattr.7.html) explains extended attributes as name/value pairs associated with filesystem objects, including namespaces with different access rules; attribute limits may vary by filesystem. The [getxattr(2) manual](https://man7.org/linux/man-pages/man2/getxattr.2.html) describes retrieving the named value, including errors for absence and unsupported extended attributes. Attribute support is a property of the filesystem and access pathway, not merely the Linux kernel's API availability. A client can have permission to read a file yet be unable to read or preserve some of its metadata.

The [Python 3.12 shutil documentation](https://docs.python.org/3.12/library/shutil.html) defines copyfile as copying contents and copy2 as attempting to preserve metadata, with copystat copying extended attributes on Linux where possible. Copy2 may not preserve all metadata and does not raise an exception merely because it cannot preserve metadata (other errors can be raised). The [Python 3.12 os documentation](https://docs.python.org/3.12/library/os.html) documents getxattr, listxattr and setxattr on Linux. Successful return from a copy function is not the acceptance gate for a required attribute.

## Define a minimal metadata contract

Before changing the workflow, list each application provenance value necessary for correct downstream interpretation. For an immutable checkpoint shard this could be the serialization version associated with a manifest, a coordinate-system declaration, or a generation tag. Decide which properties are canonical in the manifest and whether any duplicate attribute must agree with it. The generation identifier should be drawn from an authoritative, validated record, not inferred from a path suffix, copied object's apparent creation time, or its own untrusted metadata.

An example site contract consists of a payload digest, exact length, one required user-namespace attribute with a bounded value, and the expected attribute value independently recorded in the generation manifest. The attribute key in this guide is synthetic and not a vendor or scientific standard. Treat value bytes as bytes; explicitly decode only if the agreed schema specifies an encoding. Preserve intended attribute values across copy boundaries but do not copy arbitrary namespaces or disclose raw attributes. User-managed attribute names and values can contain private data. They can also be changed by authorized actors with write access. They provide no authenticity or immutability by themselves.

| Evidence from transfer | Decision |
| --- | --- |
| Payload length and expected digest match | Accept the content component only |
| Required attribute missing | Metadata boundary failed, even when contents match |
| Attribute present but stale | Reject generation or provenance association |
| Attribute access unsupported or denied | Unknown correctness, not equivalent to absent-in-source; fail closed when required |
| Both approved attribute and payload match independent expected values | Candidate may proceed to the application restart or interpretation check |

Separate access control from application data: never relabel files, copy security or trusted attributes, or traverse other users' objects for this test. If target storage cannot support the required user attribute, evaluate an explicitly versioned companion manifest instead. An optional metadata copy in the software does not waive the application contract. Verify the manifest's identity and ordering, and ensure sidecar publication is part of the same accepted generation. Do not treat a copied data file plus an asynchronously copied, independently mutable sidecar as an atomic generation.

## Run a small local negative-control transfer

This fixture writes a deterministic 2176-byte payload to a private temporary directory, sets a synthetic user attribute, then makes a byte-only copy and a best-effort metadata copy. Validate both copies against the same bytes. One intentionally lacks the attribute and should fail; the other is checked for preservation rather than assuming that copy2 succeeded. Deliberately replace the copied attribute with a stale synthetic generation tag to verify that presence alone is inadequate. No existing path, filesystem settings or security labels are changed.

Executed on Linux 6.18.64 with Python 3.12.16, using tmpfs for the private temporary directory. The test demonstrates the local supported attribute behavior, not any vendor parallel filesystem or object API behavior. In your isolated environment, lack of required xattr support is a valid negative outcome; do not change the host or mount configuration to force this fixture to pass. Save as xattr-copy.py.

```python
import hashlib, os, pathlib, shutil, tempfile

digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
key = "user.wirewalk.synthetic_generation"
value = b"checkpoint-0013"
payload = b"wirewalk-fixture\x00" * 128
with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    src, bare, preserved = (root / name for name in ("start", "bare", "preserved"))
    src.write_bytes(payload)
    os.setxattr(src, key, value)
    shutil.copyfile(src, bare)
    assert digest(src) == digest(bare)
    assert key not in os.listxattr(bare)
    print("copyfile: matching SHA-256, required provenance missing")
    shutil.copy2(src, preserved)
    assert digest(src) == digest(preserved)
    assert os.getxattr(preserved, key) == value
    print("copy2: payload and allowlisted xattr verified")
    os.setxattr(preserved, key, b"checkpoint-0009")
    assert digest(src) == digest(preserved)
    assert os.getxattr(preserved, key) != value
    print("same bytes, stale generation: rejected")
```

```console
$ python xattr-copy.py
copyfile: matching SHA-256, required provenance missing
copy2: payload and allowlisted xattr verified
same bytes, stale generation: rejected
```

The content hash matched in each case. The local test successfully preserved the synthetic attribute with copy2 and detected both the missing and the stale value. Its positive result establishes only that the tested temporary filesystem and copy API path worked together. It does not prove that server-side copies, NFS, gateway transports, object replicas, archives or vendor storage adapters preserve the namespace. Migration across heterogeneous stores should be treated as a series of individually verified conversion boundaries.

## Acceptance on a staged transfer path

Use a small approved dataset in private source and destination scratch locations on the exact candidate filesystems; no client records, shared production data or privileged xattr operations. Verify mount, client, server and copy-tool versions and capabilities. The findmnt -T PATH and stat PATH commands can establish source and destination filesystem context when run against those paths by an authorized tester; neither alone proves attribute support. If a storage service advertises metadata preservation, consult the exact deployed release documentation, including the namespace and access restrictions, before defining the production contract.

Exercise the transport that the application actually uses, including any staging wrapper, archive formation or extraction and restart materialization. For each transfer, validate the source against the authoritative generation record before the copy; copy an immutable source to a new candidate object; verify exact destination length, digest and the allowlisted attribute's bounded value; then verify that the actual downstream reader accesses that same object and obtains the required scientific interpretation. For mutable names use a documented rooted path or open-descriptor identity contract to avoid a check-and-use race. The fixture does not implement that concurrency protocol.

Include four small controlled cases: current generation with correct bytes and metadata; missing attribute; same bytes with stale metadata; different bytes with a matching metadata value. An unsupported or access-denied lookup must remain distinct from a definite absence. Check interrupted staging and retry behavior so partial metadata never becomes an admitted state. Verify actual restart against a small known-answer scientific workload or parser output after the copy passes all byte and metadata requirements; labels alone do not establish a solver-correct result.

If a source was concurrently modified, invalidate the run rather than matching its destination to a changing reference. Record hashes, non-sensitive generation labels, approved attribute schema, destination identity and observed readback status without logging unapproved attributes. Measure staged transfer duration, validation cost and successful restart time only after known-answer controls pass, comparing to the current workflow with the same files and verification policy. No throughput, persistence or restart performance was measured in this fixture.

The safe rollback is to reject the new generation, retain the previous validated checkpoint and remove only private candidate files created for the test after readers release them. If a required attribute cannot cross the boundary, change the contract via an explicitly reviewed manifest design or retain the incumbent transfer path. Do not make failures disappear by silently ignoring copy2 metadata limitations or converting required attributes into warnings.

See [multi-terabyte transfer checksums](/writing/verifying-multi-terabyte-transfer-checksums/), [rooted checkpoint shard resolution](/writing/hpc-checkpoint-rooted-path-resolution-qualification/) and [atomic checkpoint generation exchange](/writing/hpc-checkpoint-atomic-exchange-generation-qualification/) for distinct content, namespace and commit boundaries. An attribute verified at one boundary is not a durability or authorization guarantee at another.
