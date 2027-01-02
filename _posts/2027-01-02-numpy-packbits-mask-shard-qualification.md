---
layout: post
title: "NumPy packed masks: preserve bit ownership across shard boundaries"
seo_title: "NumPy packbits: Scientific Mask Shard Boundary and Bit Order Validation"
description: "Qualify packed scientific data masks across rank, storage and restart boundaries with explicit logical lengths, bit order and independent bit checks."
summary: "A small native NumPy fixture tests the shift introduced by concatenating independently padded masks and verifies exact global mask reconstruction."
date: "2027-01-02T01:31:56-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/numpy-packbits-mask-shard-qualification/
tags:
- NumPy
- Scientific Data
- Bit Packing
- Parallel I/O
- Benchmarking
content_type: How-to
domain: HPC application performance
application: NumPy
app_family: scientific-computing
reference_topics:
- applications
- parallel-programming
- benchmarking
- reliability
---

Scientific data pipelines often transport validity masks alongside floating-point fields, observations, sampled simulation outputs or derived classifications. Packing each Boolean flag into a single bit cuts the logical mask payload relative to a one-byte-per-flag representation. The optimization is particularly attractive when a mask accompanies every field in a multiphysics ensemble or when a high-volume sparse selection must cross a fabric. The mistake is to treat a byte array created on one rank as a globally aligned segment just because all ranks call the same packing function. If a rank owns a nonmultiple of eight elements, its final byte contains padding. Concatenating the local bytes inserts that padding into the middle of the global logical array. The subsequent values can appear to be valid but become attached to the wrong coordinates.

The [NumPy 2.3 packbits reference](https://numpy.org/doc/2.3/reference/generated/numpy.packbits.html) describes conversion of logical array values to unsigned bytes, bit ordering and padding of the result. The corresponding [unpackbits reference](https://numpy.org/doc/2.3/reference/generated/numpy.unpackbits.html) documents the axis, bit-order and count controls; importantly, requesting more bits than the payload contains can pad the answer with zeros. A reader therefore cannot use successful decoding as evidence that the source record had the required original byte length. The test below uses NumPy 2.3.5 in a bounded local process. No interconnect, distributed filesystem or accelerator transfer performance was measured.

## Define the logical mask before the storage format

The scientific data contract needs a stable global shape, dimension order, field identity, generation and selection semantics. Decide whether one means included, invalid, solid, or another specific condition. The source might be Boolean or consist of nonzero integer flags; a producer cannot silently collapse a multi-valued classification into one bit per element unless that is the expressly intended mapping. Record the logical shape, the packing axis, the bit order, the global index range and the number of valid bits in each record. If dimensions are flattened, record traversal order explicitly. A Fortran-oriented field and a row-major flattened view may carry identical shapes and byte counts while assigning every bit to a different cell.

Next decide where padding belongs. A file format may preserve padded, independently addressable records, in which case each record carries its own valid length and byte offset. A dense global mask instead has a single logical origin and contiguous bits. Independent rank-local encoders can produce parts of this stream if all interior boundaries align with a byte, or if an explicitly designed merge transfers boundary bits into the globally owned byte. Do not let two ranks write independent fragments of the same byte nonatomically. A simpler, if memory-intensive, correctness baseline is to decode each record using its own bit count, assemble the logical flags and repack once. The fixture implements that last baseline.

The global interval ownership proof comes before repacking. For each generation reject missing intervals, overlap, duplicate commits, invalid shape, unexpected bit order and any payload length other than the ceiling of the logical bit count divided by eight. Define whether unused tail bits must be zero; NumPy-generated records have zero padding, so this is a useful integrity rule for that declared format. Unequal partition sizes are expected, including an empty record when allowed by the schema; they must not change any other record's origin. A count from unpackbits alone cannot prove coverage.

## A native thirteen-cell fixture

Save this bounded test as `mask_pack.py`. The mask is split after its fifth value. Both independently packed records contain one byte, but the first has three unused high bits in little-endian bit order. The two-byte whole mask is exactly the same length as the incorrect concatenation, so a length check at the aggregate alone would miss the defect. The independent byte oracle computes values directly from each global index, not through another call to packbits. In addition to an exact byte comparison, the test checks the logical mask and its invalid tail bits.

```python
import numpy as np
mask = np.array([1,0,1,1,0,0,1,0,1,1,0,0,1],dtype=np.uint8)
split = 5
parts = [mask[:split],mask[split:]]
packed = [np.packbits(p,bitorder='little') for p in parts]
expected = np.packbits(mask,bitorder='little')
naive = np.concatenate(packed)
# Receiver knows each logical length; trim per record before repacking.
joined = np.concatenate([np.unpackbits(b,count=len(p),bitorder='little')
                         for p,b in zip(parts,packed)])
rebuilt = np.packbits(joined,bitorder='little')
# Independent reference: set individual bits by global index.
oracle = [sum(int(mask[i]) << (i-j)
              for i in range(j,min(j+8,len(mask))))
          for j in range(0,len(mask),8)]
print('NumPy',np.__version__)
print('local bytes:',[p.tolist() for p in packed])
print('naive decoded:',np.unpackbits(naive,count=len(mask),bitorder='little').tolist())
print('expected bytes:',expected.tolist(),'rebuilt:',rebuilt.tolist())
print('independent byte oracle:',oracle)
print('valid bits:',int(joined.sum()))
assert np.array_equal(joined,mask)
assert np.array_equal(rebuilt,expected) and rebuilt.tolist()==oracle
assert not np.array_equal(np.unpackbits(naive,count=len(mask),bitorder='little'),mask)
assert np.unpackbits(rebuilt,bitorder='little')[len(mask):].sum()==0
```

Actual local execution January 2, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python mask_pack.py
NumPy 2.3.5
local bytes: [[13], [154]]
naive decoded: [1, 0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 1, 1]
expected bytes: [77, 19] rebuilt: [77, 19]
independent byte oracle: [77, 19]
valid bits: 7
```

The first local byte has decimal value 13, representing logical values 1, 0, 1, 1 and 0 in low-to-high order. Concatenating local bytes produces a thirteen-bit decoded array with cells misplaced despite the correct output size. Exact reconstruction produces bytes 77 and 19, matching the independent bit-position oracle. There are seven selected cells. An aggregate population count is still a weak scientific acceptance check because exchanging two cells with different values can preserve that count. Require positional equality to a reference mask for the small test, or verify coordinate-keyed selections and domain observables where the full mask is large.

## Plan bounded streaming and measure the real savings

Under the explicitly declared one-byte Boolean or unsigned-byte input representation, a billion logical flags occupy one billion input bytes. One densely packed stream occupies 125 million bytes, ignoring record metadata. If many independently stored records have odd lengths, the actual storage is the sum of the ceiling of each record length divided by eight. It is not necessarily the ceiling of the global length divided by eight. The local encoding overhead is at most seven padding bits per record, but the scheduling and communication overhead may dominate payload for tiny shards.

These are modeled payload calculations, not performance measurements. Measure encode, receive, reconcile, decode and any global re-encode time separately on a representative field layout. Capture end-to-end accepted masks per second and total peak working set. Allocating a full decoded mask at the central merger could eliminate the intended memory advantage: a bounded implementation instead uses byte-aligned ranges where possible or assigns each boundary byte to one deterministic writer. For multidimensional arrays, measure the selected axis and actual strides. Shuffling or copying a noncontiguous view before packing may consume more memory bandwidth than the bit conversion itself. Time the entire path from owned logical flags to the accepted storage format, not only the optimized inner call.

If the objective is direct reads by coordinate, compare the random-access amplification of independently padded records with a dense stream. Keep index metadata with the same generation as the packed bytes. A restart that opens a mask from a different mesh or checkpoint can be mathematically wrong even if its bytes are intact. Require a manifest that binds the mask version to the scientific field and coordinate mapping, not just a digest of the bit payload.

## Acceptance and rollback

Use a disposable validation data set with nonuniform flags and several uneven shard lengths: 0 where supported, 1, 7, 8, 9 and a prime-size range. Repeat for each permitted bit-order setting and verify independent indexing with both all-zero and patterned inputs. Intentionally alter a length, drop and replay a range, reverse bit order and change a padded bit. The loader must reject the malformed records or identify a failed scientific oracle before admitting the generation. Include an exact round-trip of the record-level metadata and the aggregate coordinate order, not just a mask checksum. For the intended production application, compare selected scientific values, not only the count of selected mask cells.

Perform this admission using a new output generation on scratch storage. Retain the previous accepted uncompressed mask or independently validated format and its mapping. Never convert the only copy of an input checkpoint in place. If the proposed format fails exact indexing or accepted-result cost, discard the candidate output and return to the last accepted mask. Do not merge a partially rebuilt packed stream with the old metadata, because the mismatch can produce an apparently well-decoded but incorrect selection.

## Related engineering guides

- [NumPy memory-mapped binary schema admission](/writing/numpy-memmap-binary-schema-admission/) — shape, layout, and binary-generation contracts.
- [NumPy weighted histogram shard edge qualification](/writing/numpy-weighted-histogram-shard-edge-qualification/) — align partitions to shared numerical semantics.
- [HPC Applications](/applications/) and [Reference Library](/library/).
