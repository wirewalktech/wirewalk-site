---
layout: post
title: Qualify fs-verity identity for immutable HPC reference datasets
seo_title: 'Linux 6.18 fs-verity: Immutable Dataset Digest Admission'
description: Distinguish filesystem verity enforcement from plain content hashes, validate measured identity and plan immutable reference-data publication and recovery.
summary: A native local ioctl negative observation and explicit synthetic digest-policy fixture support a target acceptance procedure without claiming active fs-verity on the local filesystem.
date: "2027-01-02T05:38:44-05:00"
category: Parallel Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/linux-fsverity-immutable-dataset-admission/
tags: [HPC, Linux, fs-verity, Data integrity, Reference datasets, Acceptance]
content_type: Technical guide
domain: Immutable scientific dataset acceptance and storage assurance
reference_topics: [storage, os-kernel, reliability, security, benchmarking]
---

Scientific workflows often reuse parameter databases, model-weight files, lookup tables or initial-condition datasets across many jobs. A reference file may remain unchanged for months while other files on the same filesystem are updated continually. It is possible to preserve a well-documented expected content identity and still accidentally give a job a mutable copy. A file with its usual name, plausible size and expected POSIX owner is not necessarily the expected generation. Rehashing a very large file for every small reader may be undesirable, yet simply skipping verification sacrifices an important correctness boundary. The storage design needs to make explicit what identity was approved and how the consumer confirms it.

The [Linux kernel 6.18 fs-verity documentation](https://docs.kernel.org/6.18/filesystems/fsverity.html) describes a file-level mechanism that builds a Merkle tree and makes an enabled file read-only. Reads are verified against that tree. Applications can retrieve the file's fs-verity digest and use a trusted identity or signature policy. The documentation distinguishes fs-verity from dm-verity: the former applies to independently managed files on a read-write filesystem, while dm-verity protects a read-only block-device representation. Neither establishes by itself that a scientific file is the correct dataset for the experiment. The expected identity must come from a trusted, versioned authority separate from the candidate file.

This article is scoped to immutable local reference objects and supported Linux filesystem implementations, not a claim that a parallel filesystem or an arbitrary shared mount implements the ioctl. The Linux 6.18 documentation discusses filesystem support and enabling requirements, which depend on kernel configuration and filesystem features. A vendor-specific distributed-storage integrity feature is not evidence that a Linux file-level fs-verity interface exists for that volume. The local runner in the fixture below could not provide a measured fs-verity digest and rejected the file. No filesystem feature, kernel parameter, cryptographic trust store or production dataset was changed.

## Define the exact identity contract

An ordinary SHA-256 checksum of the complete file is different from an fs-verity file digest. As documented by the kernel, the fs-verity digest hashes the fs-verity descriptor, which includes parameters and the Merkle root. It is not generally the raw file hash or even simply the Merkle root hash. Record the digest algorithm and exact byte length, version and relevant parameters in the authorized release evidence. A policy comparison must use the expected digest produced using the matching fs-verity representation, not compare output of sha256sum directly to FS_IOC_MEASURE_VERITY. A plain digest can be retained as a separate copying and interoperability control.

| Identity layer | Evidence | Interpretation |
| --- | --- | --- |
| Logical dataset ID | Versioned release ID and manifest | Defines which inputs the scientific workload requires |
| Ordinary content digest | Bytewise file identity for the declared representation | Useful for verifying transfer but not evidence of enabled verity |
| Measured fs-verity identity | Supported ioctl, expected algorithm, measured digest bytes and length | Kernel-specific enabled-content identity |
| Trust source | Approved expected value or properly verified signature | Establishes provenance of expected identity |
| Dataset admission | All required files, versions and scientific known-answer checks | Complete workload input eligibility |

The kernel API uses FS_IOC_ENABLE_VERITY to enable fs-verity with defined parameters and FS_IOC_MEASURE_VERITY to retrieve a digest for an already enabled file. The documentation also describes an attribute visible through statx for fs-verity-enabled files. An attribute alone is not a measurement of the expected identity. If the consumer merely trusts a boolean property read from a path and then opens that path independently, a replacement may be read instead. The consumer should qualify and retain the opened descriptor for the actual input, apply an expected-content check to that object and use it consistently. If a scientific library can only open names, design the immutable named-generation and access policy explicitly; do not presume an earlier descriptor measurement is automatically attached to every later pathname open.

A successfully enabled file cannot be opened for writing or truncated, but that fact does not make its filename permanent or guarantee availability, replication or correct permissions. File-level integrity does not replace a trusted directory/manifest strategy, validated generation selection, independent backup and recovery, or the application's correctness tests. The kernel describes restrictions including direct I/O behavior on verity files; the protected read path must not be assumed to behave identically to one tuned for unprotected direct I/O. Verify the exact application's read mechanism and target provider behavior rather than infer performance or compatibility.

## Use a negative native control and explicit policy model

The Python fixture below runs only on Linux x86_64 using the generic ioctl layout described by the installed Linux UAPI header. The measurement header has two 16-bit fields followed by a flexible digest array; the ioctl size encodes the fixed header size, while the supplied buffer reserves digest capacity. A fresh file is created in a private temporary directory, opened read-only and queried with FS_IOC_MEASURE_VERITY. The program deliberately does not enable verity. A missing or unsupported measurement is a fail-closed control, and other unexpected errors propagate.

A separate in-memory function compares synthetic results using expected algorithm, byte length and bytes. These are deliberately invented digest values for policy testing, not cryptographic digests of measured verity files. Save as verity_gate.py. The code was executed on Linux 6.18.64 with Python 3.12.16. It requires no privilege, creates only its disposable fixture directory and deletes the private file afterward. The actual native error distinguishes this environment from a successful verity-enabled target.

```python
import errno, fcntl, os, struct, tempfile

# Linux x86_64 generic ioctl ABI: _IOWR('f', 134, struct fsverity_digest).
# Header has two unsigned 16-bit fields then flexible byte array.
FS_IOC_MEASURE_VERITY = (3 << 30) | (4 << 16) | (ord("f") << 8) | 134
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "plain")
    with open(path, "wb") as f:
        f.write(b"fixture")
    with open(path, "rb") as f:
        buf = bytearray(struct.pack("=HH", 0, 64) + b"\0" * 64)
        try:
            fcntl.ioctl(f, FS_IOC_MEASURE_VERITY, buf, True)
        except OSError as ex:
            if ex.errno not in (errno.ENODATA, errno.ENOTTY, errno.EOPNOTSUPP):
                raise
            print(f"plain file: {errno.errorcode[ex.errno]}; reject")
        else:
            raise AssertionError("fresh plain file unexpectedly measured")

def admit(expected, result):
    # Synthetic measurement results, not real Merkle digests.
    if result is None:
        return False
    alg, digest = result
    return alg == "sha256" and len(digest) == 32 and digest == expected

wanted = bytes([17])*32
assert admit(wanted, ("sha256", wanted))
assert not admit(wanted, None)
assert not admit(wanted, ("sha256", bytes([34])*32))
assert not admit(wanted, ("sha512", wanted))
print("synthetic identity gate: matching digest admitted; missing, wrong digest and wrong algorithm rejected")
```

```console
$ python --version
Python 3.12.16
$ python verity_gate.py
plain file: ENOTTY; reject
synthetic identity gate: matching digest admitted; missing, wrong digest and wrong algorithm rejected
```

The native query returned ENOTTY locally, meaning this filesystem/ioctl combination did not provide the requested measurement. This is not a claim that the entire host kernel lacks fs-verity or that some other mount would be unsupported. On a different correct test filesystem the same negative plain-file query could return ENODATA; the kernel documentation distinguishes these error classes, and a filesystem lacking the feature can also return EOPNOTSUPP in documented contexts. The local model rejected missing, wrong and conflicting algorithm results and admitted the constructed matching value. It neither created nor measured a real protected file, did not verify a signature and did not demonstrate corruption detection or a performance advantage.

If the target design requires fs-verity, target approval remains blocked until a real supported positive measurement is produced on the exact destination. Do not substitute the synthetic matching-byte case for that evidence. The manual kernel interface illustration is scoped to the specified ABI; production code should use a supported native interface or the actual compiled UAPI for the deployed architecture rather than assuming generic ioctl numeric encodings across all systems.

## Prepare a controlled target qualification

Use a nonproduction filesystem that the storage owner explicitly prepared for this experiment. Confirm the deployed kernel version, filesystem type and feature configuration, and installed userspace tools. The kernel documents enabling options and the [upstream fsverity-utils repository](https://git.kernel.org/pub/scm/fs/fsverity/fsverity-utils.git/) describes the utility. The target environment needs supported kernel/filesystem features and an approved userspace implementation. Do not enable an on-disk filesystem feature, reformat a device or change kernel signature settings without a separate storage-owner change process. The plan assumes that the necessary capability has already been enabled on isolated storage, or that this test stops as unsupported.

Read-only preflight examples in the actual staging context:

```bash
uname -r
findmnt -T /approved-test-dir
fsverity --help
```

This is a proposed command sequence, not a target execution record. Replace the placeholder with the approved disposable directory; record the mount visible to the actual consumer, installed tool options, application/kernel context and kernel support information. Reject tests if the intended directory is not on the prepared filesystem. Verify file permissions and no running workload has a write handle to the private fixture. Start with a small known reference object whose raw bytes and scientific interpretation are unambiguous.

Using the documented installed utility, create a new private file, write the synthetic content, close its write handles, establish the approved durability and publication staging steps, and then enable verity on this private copy. Enabling makes that file read-only; do not test this operation on an existing dataset or assume an in-place disable path. Keep a separate ordinary fixture with the same bytes so the rollback does not depend on undoing enablement. Record the actual enable parameters, resulting digest algorithm and identity from the measurement utility or native ioctl, and the expected precomputed or independently approved verity identity. A digest first generated and trusted from the candidate alone is not a meaningful independent approval.

Build distinct positive and negative controls:

- **Positive enabled reference:** measure the protected fixture on the exact target mounted filesystem. Confirm that the measured algorithm and digest agree with the independently established expected identity and perform the known-answer scientific input check. Test the intended application read path and keep the actual input object associated with the measurement.
- **Plain file containing identical ordinary bytes:** supply the unprotected copy to the strict fs-verity admission path. The raw content hash may match while measured enabled identity is absent. Require rejection if the approved policy requires verity, without silently falling back to a plain hash.
- **Protected different content:** generate a separate disposable fixture that differs at a known position, finish its write phase and protect that independent file using matched parameters. Its measured identity must not be admitted for the original generation. Verify this is a policy mismatch, rather than claiming that intentionally different and properly protected content has failed internal kernel verification.
- **Write/truncation negative control:** only on the disposable protected copy, test an explicitly authorized attempted write using an isolated process and record the actual error. Reopen and remeasure the known fixture. Never damage raw blocks to demonstrate integrity on a shared system; kernel documentation and isolated filesystem test suites can inform a separately engineered corruption validation.
- **Backup/restoration:** copy the private fixture to a separate approved target and test the identity and restoration evidence. The kernel 6.18 documentation explains that copying or backing up and restoring ordinary file content does not automatically preserve fs-verity because the Merkle metadata is not directly accessible through the ordinary file path. Require measured positive enforcement again after restoring and re-enabling through the approved process. Do not assume a verified source implies a verified destination.

Measure elapsed staging and enable time, verified cold and warm data access under actual intended configuration, accepted scientific work per elapsed time, backing capacity, and any failures. Match file length, access pattern, software build, kernel/provider state, target medium and required checking policy. Do not present the metadata measurement alone as proof that every byte of a large file was read during a benchmark; fs-verity validates data as accessed. If the job requires every required object and payload section, reconcile exactly that workload input coverage. A short reading test does not establish the cost or behavior at full scale.

## Admission and rollback

Only admit a protected reference generation when every expected file is present, its actual opened-object verity digest and algorithm match authorized evidence, and the application's scientific correctness checks succeed. Missing feature support, incomplete signature or identity evidence, unapproved raw-hash fallback and path-generation mismatches are explicit holds. A separate policy that permits unprotected storage needs a separately justified full-content verification and mutation/access contract rather than pretending it provides equivalent kernel enforcement. When the protected fixture must be replaced, stage a new generation instead of trying to alter the already protected file.

If the test fails, stop the synthetic job, retain the observed errors/digests and mount evidence, restore the previous approved dataset pointer and clean only test objects through the documented procedure. Keep prior known-good reference objects and source records intact. Do not alter a signature trust configuration or filesystem features as an automatic troubleshooting reaction.

See the [immutable memfd worker payload qualification](/writing/hpc-memfd-immutable-payload-seal-qualification/) for a separate local-memory mutability mechanism, and the [checkpoint xattr provenance copy qualification](/writing/hpc-checkpoint-xattr-provenance-copy-qualification/) for evidence about preservation of required metadata across copying. Neither mechanism substitutes for measured file-level verity identity on the actual supported destination.
