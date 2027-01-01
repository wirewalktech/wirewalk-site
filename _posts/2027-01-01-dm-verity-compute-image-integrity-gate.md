---
layout: post
title: "Qualify immutable HPC compute-node root images with dm-verity integrity evidence"
seo_title: Linux dm-verity Read-Only Root Image Integrity for HPC Provisioning
description: Validate Linux 6.12 dm-verity data and hash-tree pairing, trusted root digest, writable-state boundaries and rollback for immutable compute images.
summary: A release method distinguishes block integrity from trusted provenance and proves that immutable OS images remain compatible with HPC workloads.
date: "2027-01-01T15:28:37-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/dm-verity-compute-image-integrity-gate/
tags: [Linux, Provisioning, dm-verity, Immutable Images, Security, HPC]
content_type: Technical guide
domain: HPC host provisioning
reference_topics: [provisioning, os-kernel, security, reliability, storage]
---

A shared compute image is a high-leverage artifact. If thousands of nodes boot the same compromised or damaged base filesystem, a provisioning system can reproduce the defect just as effectively as it reproduces a good image. A whole-file checksum at artifact delivery helps, but it does not continually validate the blocks a running immutable root filesystem reads.

Linux dm-verity provides a read-only block integrity target. It can be one layer of a compute-node release design, not an assumption that every existing HPC image supports it. This guide is based on the Linux 6.12 [dm-verity documentation](https://docs.kernel.org/6.12/admin-guide/device-mapper/verity.html) and the [veritysetup manual](https://man7.org/linux/man-pages/man8/veritysetup.8.html), which documents userspace validation without target activation. The procedure is proposed for an isolated build/staging system. No kernel mapping, root filesystem, production node or actual veritysetup operation was performed. A local standard-library demonstration tests the conceptual digest dependency only.

## Decide what must be immutable

Separate the image into base operating system, writable node-specific state and external workload storage. For example, a read-only base might contain the kernel drivers and runtime dependencies covered by the release. Writable state could include logs, scheduler state appropriate to the node role, scratch, caches and generated configuration. Determine these from the existing deployment's documented requirements, not a generic whitelist.

The integrity target verifies data at its block boundary; it does not attest every runtime mount, the bootloader itself, an external parallel filesystem or an overlay that shadows files in the base. The design must explain the actual boot trust chain, origin of the root hash and any writable paths that can change execution. An authenticated root digest delivered independently of altered filesystem and hash-tree data is essential. If an attacker could replace that digest with a value for their altered image, the Merkle tree alone would not establish authentic provenance.

The kernel target configuration includes the data device, hash device, block sizes, count, hash location, algorithm, root digest and salt. Store those parameters as release metadata. A root digest identifies the selected protected region under these settings; bytes outside the configured block count are not verified by that mapping.

## Verify existing artifacts without activating a device

Arrange an approved copy of the candidate data and its corresponding hash device in an isolated environment. This example assumes the artifacts already exist, are available as read-only authorized block devices supported by the installed veritysetup release, and were formatted with a verity superblock. Do not derive a new hash tree on the data under examination.

```bash
veritysetup --version
veritysetup verify --root-hash-file /approved-release/root-hash.txt \
  /dev/<approved-candidate-data-device> \
  /dev/<approved-candidate-hash-device>
```

Replace placeholders with the verified staging-device identities, not production volumes. Confirm the command syntax against the installed utility's manual before use. A no-superblock layout, custom offset, alternate block size or forward-error-correction setup requires the original formatting parameters, including any required FEC device. The root-hash file must come from the authenticated release manifest; do not generate it from the suspect data.

The documented verify action performs userspace verification without creating the kernel mapping. A nonzero exit is a hold for investigation, whether caused by corrupted data, a mismatched root hash, incorrect geometry or environmental error. A zero exit is evidence for that precise verification, not boot success or firmware trust. Retain exact command, exit status, version, artifact identifiers and parameter manifest in the private release record.

Check that the selected image's protected size is the expected full immutable region, hash device and data are the exact paired release, and no unexplained mutable boot path can bypass the protection. Do not use corruption-ignore policy to make a readiness gate pass.

## Why a changed leaf cannot keep the same trusted root

A conceptual binary Merkle tree has leaf hashes over data and parent hashes over child hashes, ultimately producing a root digest. The kernel's actual on-disk format has salt, data and hash block layout, alignment and padding rules; the following intentionally does not implement dm-verity or claim compatibility with the kernel format.

```python
import hashlib

def h(data):
    return hashlib.sha256(data).digest()

def root(blocks):
    leaves = [h(b) for b in blocks]
    while len(leaves) > 1:
        assert len(leaves) % 2 == 0
        leaves = [h(leaves[i] + leaves[i+1])
                  for i in range(0, len(leaves), 2)]
    return leaves[0]

clean = [b"image-part-A", b"image-part-B",
         b"image-part-C", b"image-part-D"]
trusted = root(clean)
altered = clean.copy()
altered[2] = b"image-part-X"
print("original matches trusted:", root(clean) == trusted)
print("altered matches trusted:", root(altered) == trusted)
print("regenerated root identifies altered:",
      root(altered) == root(altered.copy()))
```

This local January 1 standard-library fixture returned:

~~~text
original matches trusted: True
altered matches trusted: False
regenerated root identifies altered: True
~~~

The third result shows why storing a hash next to the image without a separate trust decision is insufficient. It does not simulate kernel corruption signaling, performance or a malicious key compromise.

## Boot the exact image on isolated canaries

A successful offline validation is only the first stage. Boot through the documented distribution-supported immutable-image integration on staging hardware, checking the expected boot and root identity, the appropriate verity mapping via the supported read-only inspection tool, mount flags and writable paths. Confirm that the image is not silently using a conventional unprotected root after an error; verify the boot trust policy and root digest relationship through the platform's authorized evidence workflow.

Run a known-answer scientific application and representative GPU/fabric workload, along with an approved login and scheduler admission exercise. Compare cold boot time, image delivery bytes, startup time, accepted scientific outputs, peak host memory and representative I/O latency with the previous qualified image. The integrity check uses hash work and hash-block reads; its cost depends on workload, device and cache state. No throughput uplift or acceptable overhead is asserted here.

Deliberate corruption testing is optional, limited to a disposable artifact in a dedicated lab with no production identifiers or device mappings. Use your organization's approved negative-test procedure and expected failure policy; do not inject faults into a deployed node image. The Linux 6.12 docs describe multiple optional handling behaviors, including verifying at most once; that option weakens detection of subsequent online modification and should not be enabled merely to improve a benchmark.

Specify how to restore a previously approved complete image plus matching digest, hash tree and boot metadata. Switching only one component can cause a false boot failure. Roll back through the provisioning maintenance process and validate the restored protection state and application result.

Architects should require artifact integrity, digest provenance, protected mount visibility, functional acceptance and rollback as separate release gates. Where writable root operation is essential, dm-verity may be the wrong abstraction; prefer the appropriate authenticated deployment workflow rather than forcing an incompatible design. See [node-local state during reimages](/writing/node-local-state-and-the-reimage-that-erases-it/) and [BCM image drift release validation](/writing/bcm-image-drift-release-validation/).
