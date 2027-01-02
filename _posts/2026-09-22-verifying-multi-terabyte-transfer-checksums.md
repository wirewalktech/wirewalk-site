---
title: "Verifying a multi-terabyte transfer: which checksum, and at what rate"
category: Storage
tags: ["S3", "Object Storage", "Checksums", "CRC64NVME", "Data Integrity", "ETag", "Data Transfer"]
summary: >-
  A transfer that reports success has told you about HTTP status codes, not
  about bytes. Verifying tens of terabytes is tractable, but only if you pick a
  checksum the provider will actually give you for whole objects.
date: "2026-09-22"
last_reviewed: "2026-10-17"
series: "HPC and AI infrastructure engineering"
seo_title: "Large S3 Transfer Verification: Checksums and Multipart ETags"
description: "Verify large S3 transfers with whole-object checksum semantics, account for multipart ETags and measure hashing throughput alongside storage load."
---

For data that will feed months of analysis, matching object counts and byte sizes is not enough to check a bulk download. Those checks catch missing or truncated files, but corruption inside a large object needs a content comparison.

Before starting the verification pass, find out which checksum the source supplies and what bytes it covers.

**Why the transport's own checks are not enough.** In 2000, Jonathan Stone of Stanford and Craig Partridge of BBN studied two years of Internet packet traces and reported that about 1 packet in 30,000 failed the TCP checksum, on links whose own CRCs should have let almost nothing through. Their [SIGCOMM abstract](https://conferences2.sigcomm.org/sigcomm/2000/conf/abstract/9-1.htm) puts the rate at which the TCP checksum misses an error at roughly 1 packet in 200 million. They traced damage to every level of the network, not only the wire. A multi-terabyte transfer is billions of packets. TLS catches what TCP misses in flight, but neither sees what happens before encryption or after the bytes reach a disk, which is why the comparison has to be end to end.

## The ETag will usually not help you

For an object uploaded in one piece, the S3 `ETag` is the MD5 of the content, and you can
compare it directly. For anything uploaded as a multipart — which is everything large, because
that is how large objects get uploaded — the ETag is a digest *of the part digests*, with the
part count appended:

```
"a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6-7210"
```

That `-7210` is the tell: 7,210 parts. To reproduce the value you need the exact part size the
uploader used, and the part boundaries, and then you have to hash each part and hash the
concatenation of those hashes. If the uploader used a non-uniform part size, you cannot
reproduce it at all. Treat a hyphen in an ETag as "this field is not a content hash".

## Ask for a checksum that covers the whole object

Modern S3 supports additional checksum algorithms that are stored as object metadata, and the
one that matters here is whether the stored value covers the **whole object** or only parts.

{% include terminal-figure.html key="verifying-multi-terabyte-transfer-checksums" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```bash
aws s3api head-object --bucket "$B" --key "$K" \
  --checksum-mode ENABLED \
  --query '{Algo:ChecksumType,CRC64:ChecksumCRC64NVME,SHA256:ChecksumSHA256,ETag:ETag}'
```

</details>

```json
{ "Algo": "FULL_OBJECT", "CRC64": "k3Nf0pQ2vLs=", "SHA256": null,
  "ETag": "\"a1b2...-7210\"" }
```

`ChecksumType: FULL_OBJECT` is the field to look for. With CRC64NVME it is the common case, and
it means the provider is giving you one value you can compute locally over the assembled file —
no part boundaries required. `COMPOSITE` means you are back in part-digest territory and the
value is not directly comparable.

Two practical constraints that are easy to discover the hard way:

- **A ranged GET returns no checksum.** If your verification reads objects in ranges, there is
  nothing to compare. Hash the local file; take the stored value from `head-object`.
- **The algorithm has to have been set at upload time.** You cannot ask a bucket to produce a
  SHA256 for an object that was written without one. Check what is actually there before
  designing the comparison; if the answer is "nothing but a multipart ETag", your verification
  is a size-and-count check plus a re-download of a sample, and you should say so rather than
  implying a cryptographic guarantee.

## CRC64NVME locally, fast enough to not matter

CRC64NVME is cheap — a few GB/s per core with a table-driven implementation, and effectively
free next to the storage. Python with a compiled backend is sufficient:

```python
import sys
from anycrc import Model            # or any CRC-64/NVME implementation
import base64

crc = Model("CRC64-NVME")
with open(sys.argv[1], "rb", buffering=0) as f:
    value = None
    while chunk := f.read(16 << 20):     # 16 MiB reads suit a parallel filesystem
        value = crc.calc(chunk) if value is None else crc.calc(chunk, value)
print(base64.b64encode((value or 0).to_bytes(8, "big")).decode())
```

Note the base64: S3 returns the checksum base64-encoded, not as hex. Comparing a hex string to
a base64 string produces a mismatch on every object, which looks like catastrophic corruption
for the ten minutes it takes to notice.

### Try it on your own system

Before hashing terabytes, confirm that your CRC implementation and your encoding are the ones S3 uses. The nine ASCII digits `123456789` are the conventional test input, and CRC-64/NVME of them is `ae8b14860a799888` (the same check value the [crc64fast-nvme source](https://docs.rs/crc64fast-nvme/1.2.1/src/crc64fast_nvme/lib.rs.html) tests against).

```bash
python3 - <<'EOF'
from anycrc import Model
import base64
v = Model("CRC64-NVME").calc(b"123456789")
print(v.to_bytes(8, "big").hex(), base64.b64encode(v.to_bytes(8, "big")).decode())
EOF
```

```
ae8b14860a799888 rosUhgp5mIg=
```

The second value is the form `head-object` returns. If your tool prints the first and you compare it with the second, every object fails.

## The rate is a parallelism problem, not a hashing problem

Hashing is not the bottleneck; reading is. On a parallel filesystem the useful shape is many
files in flight, large reads, and no single-threaded driver walking the tree.

Two numbers from the same verification run, to show how badly this can be misjudged. An early
estimate taken while the job was running said **660 MB/s, about 26 hours**. It was computed
from the first handful of completed objects — which were the small ones, because small files
finish first. Once the large multi-terabyte objects landed, the real aggregate for the full pass
was **11.4 GiB/s, and it finished in 88 minutes**.

The estimate was not slightly off. It was wrong by a factor of 17, in the pessimistic
direction, because it extrapolated from a sample that was biased by construction. This is the
general hazard in any progress estimate over unevenly sized work: completion order is
correlated with size, so the early sample is never representative.

Practical guidance for the run itself:

- Drive concurrency from a file list, not a directory walk, so the work can be split and
  resumed.
- Pick the unit of parallelism to match the storage. Tens of concurrent readers with large
  sequential reads will saturate most parallel filesystems; hundreds will produce queueing and
  a worse number.
- Write one result line per object — key, expected, computed, verdict — so a partial run is
  still evidence and a re-run only covers what is missing.
- Report **bytes** verified, not objects. One object in a thousand can be most of the data.

## Where the job should run, and as whom

This is the part people reorganise twice. If the destination directory is owned by another user
and mode `0700`, the verification cannot run as a normal user through the scheduler, because the
scheduler runs jobs as the submitting user. Options, in order of preference:

1. Have the data owner run it, which is correct and often not practical on their timetable.
2. Run it as root on a node that has the filesystem mounted and the fast path to it.
3. Grant the verifying identity read access via an ACL — which is fine, but be aware that on
   many filesystems a later `chmod` on those paths will destroy the ACL while `chown` leaves it
   intact.

Option 2 is usually what happens. It is worth writing down which node, and why: the node that
has both the filesystem and the high-bandwidth route is frequently not the node people log in
to, and discovering that mid-run costs a restart.

## Symptom against cause

| Symptom | Cause | Resolution |
|---|---|---|
| Every object mismatches | Comparing hex against base64 | encode locally the way the API returns it |
| ETag will not reproduce | Multipart digest-of-digests | use a `FULL_OBJECT` checksum, or do not claim content verification |
| No checksum in the response | Ranged GET, or none stored at upload | `head-object` for the stored value; check it exists first |
| Throughput an order of magnitude below the filesystem | Serial reads, or one reader per small file | parallel readers, 8–16 MiB reads, list-driven |
| ETA wildly pessimistic early | Small objects complete first | weight progress by bytes, not object count |
| Verification cannot read the data | Destination is `0700` and owned elsewhere | run as owner or root; mind ACL-destroying `chmod` |

Report which comparison was performed. If the source provides an independent checksum, name the algorithm and coverage. If it does not, say that sizes and counts match, and document any sample re-downloads without presenting them as full content verification.

Related engineering method: [Verify checkpoint provenance attributes across HPC staging copies](/writing/hpc-checkpoint-xattr-provenance-copy-qualification/).
