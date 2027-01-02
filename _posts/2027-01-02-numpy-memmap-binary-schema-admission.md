---
layout: post
title: "NumPy memmap: qualify binary layout before mapping large arrays"
seo_title: "NumPy Memmap HPC: Binary Layout, Byte Order and Offset Validation"
description: Validate raw scientific array offsets, dtype, endianness, axis order and mapping modes before tuning HPC storage and memory locality.
summary: A native NumPy fixture produces wrong but correctly shaped arrays when the file schema is misread, then tests private copy-on-write isolation without touching shared data.
date: "2027-01-02T00:33:24-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/numpy-memmap-binary-schema-admission/
tags:
- NumPy
- Memory Mapping
- Data Layout
- Storage
- Benchmarking
content_type: How-to
domain: HPC application performance
application: NumPy
app_family: scientific-computing
reference_topics:
- applications
- storage
- benchmarking
- reliability
---

A visualization, inversion or reduction pipeline may read a binary simulation volume several times without needing to hold the entire volume in memory at once. Memory mapping can simplify this access, but a binary format is not a typed array unless the producer and consumer agree on precisely how the bytes correspond to scientific indices. A new reader running on a larger node can return an array with the correct dimensions and wildly wrong values, even before it encounters a performance problem. A throughput comparison performed against such a reader is invalid.

The [NumPy 2.3 memmap reference](https://numpy.org/doc/2.3/reference/generated/numpy.memmap.html) documents byte offset, shape, dtype, order and access modes. The [dtype byte-order reference](https://numpy.org/doc/2.3/reference/generated/numpy.dtype.byteorder.html) describes endian indicators. The [open_memmap reference](https://numpy.org/doc/2.3/reference/generated/numpy.lib.format.open_memmap.html) covers the separate case of arrays stored in NumPy's .npy file format. This article is about an explicitly described raw binary payload rather than all files with a binary extension. The tiny fixture executes on CPU with NumPy 2.3.5 on a private temporary file; no parallel filesystem bandwidth, cache residency or storage durability was measured.

## Establish the producer contract

Obtain a versioned description from the actual file producer. Include format identification and version bytes, payload offset, scalar type and width, machine-independent byte order, logical axis names, dimensions in the documented order, and the arrangement of elements in the payload. Record whether data contains record markers, per-slice headers, multiple fields, padding, compression or alternating components. A fixed contiguous array cannot directly represent arbitrary record gaps using the ordinary memmap constructor's order argument. If these exist, select an explicitly validated structured reader instead of guessing a shape that happens to consume the right number of bytes.

For a contiguous single array the logical payload length is itemsize times the product of extents. Byte offset plus that length must fit inside the observed immutable file. Enforce an exact length if the format promises no footer; if a footer or multiple objects are expected, verify the declared boundaries and separate each object. Do not use a write-capable mode to probe unknown input: modes other than read-only can extend a file under particular offset and shape choices, and the create/overwrite mode can destroy an existing payload. First parse and verify the metadata through ordinary bounded read-only I/O. Treat implausible dimensions, overflow in a native producer, or a failed integrity check as an admission failure, not a reason to map a larger region.

A two-dimensional C-order array places the last index nearest in memory, while for Fortran order the first index varies fastest. These are storage-order descriptions, independent of the scientific meaning of an axis. Do not choose Fortran order only because the producer is written in Fortran; a producer can write in a different traversal order, and a Python writer can deliberately use Fortran order. A small asymmetric probe with individually known coordinates gives better evidence than array min/max or shape. The endian marker must be explicit for a raw portable file; interpreting an opposite-endian scalar with the wrong dtype can preserve plausible values for some byte patterns while changing others.

## Exercise offset, element order and private writes

Save the fixture as `memmap_schema.py`. The file contains eight header bytes and six big-endian signed 16-bit values, stored with the first array index varying fastest. It is created in a private temporary directory. Four reads use the same shape: the intended view, the wrong physical layout, the wrong byte order, and the wrong offset that starts within the header. The deliberately wrong reads are only of this tiny controlled fixture. A separate private mapping demonstrates that changing a copy-on-write mapping is not equivalent to publishing a new file.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np

a = np.array([[11, 12, 13], [21, 22, 23]], dtype=">i2")
header = b"GRIDv001"
with TemporaryDirectory() as d:
    p = Path(d) / "grid.bin"
    p.write_bytes(header + a.tobytes(order="F"))
    payload = len(header) + a.size * a.dtype.itemsize
    assert p.stat().st_size == payload
    def view(order="F", offset=len(header), dtype=">i2", mode="r"):
        return np.memmap(p, dtype=dtype, mode=mode, offset=offset,
                         shape=a.shape, order=order)
    good = view()
    wrong_order = view(order="C")
    wrong_endian = view(dtype="<i2")
    wrong_offset = view(offset=0)
    print("NumPy", np.__version__)
    print("file bytes:", p.stat().st_size, "payload offset:", len(header))
    print("correct:", good.tolist())
    print("same shape, wrong order:", wrong_order.tolist())
    print("wrong endian first:", int(wrong_endian[0, 0]))
    print("wrong offset first:", int(wrong_offset[0, 0]))
    assert np.array_equal(good, a)
    assert all(v.shape == good.shape for v in
               [wrong_order, wrong_endian, wrong_offset])
    assert all(not np.array_equal(v, a) for v in
               [wrong_order, wrong_endian, wrong_offset])
    before = p.read_bytes()
    private = view(mode="c")
    private[0, 0] = 999
    private.flush()
    print("private first:", int(private[0, 0]),
          "persisted first:", int(view()[0, 0]))
    print("disk unchanged:", before == p.read_bytes())
    assert int(private[0, 0]) == 999
    assert p.read_bytes() == before
    assert int(view()[0, 0]) == 11
    del good, wrong_order, wrong_endian, wrong_offset, private
```

Actual local execution January 2, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python memmap_schema.py
NumPy 2.3.5
file bytes: 20 payload offset: 8
correct: [[11, 12, 13], [21, 22, 23]]
same shape, wrong order: [[11, 21, 12], [22, 13, 23]]
wrong endian first: 2816
wrong offset first: 18258
private first: 999 persisted first: 11
disk unchanged: True
```

The byte arithmetic checks out: a 2-by-3 array of two-byte values occupies 12 bytes, and the eight-byte header brings the controlled file length to 20 bytes. The wrong order consumes exactly the same payload but changes coordinate identity. Incorrect endian selection turns the first value 11 into 2816. Starting at the header changes the first element to a representation of the first two header bytes. None of these errors triggers a shape mismatch.

The fixture's private assignment changes the mapped view to 999 without changing the file. This is a property of the copy-on-write mode and is not a result about concurrent visibility on a particular filesystem. Keep the original file immutable for any benchmark unless the protocol specifically evaluates an output path on a private disposable dataset. NumPy documents that it does not provide a simple explicit close API for the underlying memory mapping, which may be shared by derived views. For tests requiring deterministic resource release, an isolated worker process with a documented lifetime is easier to reason about than undocumented access to internal attributes.

## Separate mapping footprint from storage traffic

Mapping a large file does not imply that its entire payload is currently resident. Distinguish the virtual mapping length, resident physical memory, private copy-on-write pages, actual bytes fetched by storage, and memory used by temporary computation arrays. For hypothetical shape 4096 by 4096 by 256 and float32, the payload is 16 GiB. Eight disjoint workers that map the file each have a 16 GiB logical view, but eight times that value is not a measured physical-memory requirement. Shared read pages can be reused under suitable operating system and mapping conditions; cgroup charging, page reclamation and locality can change outcomes. Separately budget private outputs and accidental copies. Operations that gather irregular indices or normalize into a fresh array can allocate material buffers even when the source is mapped.

For a known layout calculate a conservative per-worker scan and tile plan before execution. A Fortran-order array read by contiguous first-index ranges has a different expected locality from an access that repeatedly takes a widely strided slice. Preserve coordinate meaning while changing traversal or tile shape. Perform repeated staged measurements with an approved synthetic or sanitized dataset and report the actual stride pattern, thread count, process placement, CPU memory locality, I/O mount, shared versus local staging and allocated memory. Capture both elapsed time per valid output and resource pressure events; do not simply extrapolate a warm read through the same mapping to cold production storage.

If each worker is writing a different output region, define offsets, ownership intervals, exact final file size, metadata and completion protocol independently of the mapping interface. Correct byte-range partitioning alone does not establish filesystem-level crash safety, distributed visibility or atomic publication. A successful flush on an ordinary writable mapping is not proof that all ranks completed or that a file can survive the intended failure model. Use a separate generation, an explicit completion manifest and a validated promotion protocol appropriate to the storage system. For a plain .npy file, use its format-aware reader rather than treating its structured header as raw scalar data.

## Qualification and rollback

Begin on a private temporary dataset with fixed header, explicit endian dtype and dimensions. Confirm samples using an independent decoder or known producer values, selecting nonadjacent coordinates along every named axis. Test at least one malformed offset and one wrong dtype against only the synthetic file and require rejection by the intake validator. Check payload digest or per-range checksums, unique tile ownership and exact coverage. Establish a known small in-memory reference result, then compare a mapped traversal that emits the same scientific output under a suitable numerical tolerance. Verify memory use only with actual measurements on the chosen test environment; distinguish process-local observations from aggregate node metrics.

After the correctness gate, evaluate bounded read-only tile sizes, data placement, worker count and access order one variable at a time. Keep measurement windows comparable and report whether candidate runs read newly staged bytes or reused cached pages. Do not purge caches on a shared production cluster. If an alternate mapping order reduces elapsed time but changes a coordinate or boundary check, hold deployment. If the candidate consumes more memory or storage bandwidth than contracted, isolate the source of the extra materialization and revert to the prior approved reader configuration. Keep the original bytes and format manifest untouched. The acceptance criterion is a correctly decoded, validated scientific result produced within approved resource limits, not the largest file that can be mapped.

## Related engineering guides

- [Joblib shared memmap for scientific ensemble workers](/writing/joblib-memmap-scientific-ensemble-workers/) — worker data sharing and process lifetime.
- [NumPy reduction accumulator layout and accuracy](/writing/numpy-reduction-accumulator-layout-accuracy/) — numerical traversal validation.
- [H5py chunk-window amplification and cache qualification](/writing/h5py-chunk-window-amplification-cache-qualification/) — structured chunked datasets and I/O working sets.
- [HPC Applications](/applications/) and [Reference Library](/library/).

Related engineering method: [NumPy packed masks: preserve bit ownership across shard boundaries](/writing/numpy-packbits-mask-shard-qualification/).
