---
layout: "post"
title: "Qualify CUDA pitched-memory transfers by rectangle and byte stride"
seo_title: "CUDA Pitched Memory: 2D Copy and Byte Stride Qualification"
description: "Validate cudaMallocPitch and cudaMemcpy2D at GPU tensor boundaries with row padding, asymmetric dimensions, a nonzero-origin subrectangle and independent content checks."
summary: "Separate logical width from allocation pitch so a successful CUDA copy establishes exact tensor contents rather than merely moving the requested byte count."
date: "2027-01-02T04:35:38-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/cuda-pitched-memory-rectangle-qualification/"
tags: ["CUDA", "GPU Memory", "Tensor Layout", "Performance Engineering"]
content_type: "Technical guide"
domain: "Accelerator memory and data movement"
reference_topics: ["accelerators", "hardware", "parallel-programming", "benchmarking", "reliability"]
---

A GPU preprocessing kernel can transform every input row correctly and still present a corrupted image, attention mask or dense matrix to the next computation. The error can be introduced before the kernel begins: the producer describes a contiguous rectangle by its visible columns, while the consumer uses an allocation whose physical row stride is larger. A copy that completes successfully does not necessarily establish that every logical row was delivered to the correct destination. Conversely, copying the entire padded allocation can introduce transfer bytes unrelated to useful tensor contents, making a bandwidth comparison meaningless.

This guide uses the [CUDA 12.8.1 Runtime API memory-management reference](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__MEMORY.html) and [CUDA C++ Programming Guide](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-c-programming-guide/index.html). It qualifies a narrow two-dimensional linear-memory path, not CUDA arrays, texture objects or an arbitrary multidimensional tensor layout. The executed fixture is a deterministic byte-array model on a CPU. It does not exercise a CUDA driver, measure transfers or establish device allocation behavior.

## Describe the rectangle independently of the allocation

The runtime API `cudaMallocPitch` accepts a logical width in bytes and a height in rows and returns a device address and the allocated pitch in bytes. The allocator may pad rows for alignment. Save the returned pitch separately for every allocation; it is not a tensor shape and there is no basis for assuming two allocations share an identical pitch. The programming guide describes using that returned pitch when indexing device rows, rather than indexing through a tightly packed row-major array.

For element size E bytes, C logical columns and R logical rows, visible width is C×E. A row's base address advances by P bytes where P is the recorded pitch. Element (r,c) is addressed at r×P+c×E relative to the allocation base. Use checked size arithmetic before allocating or calculating an address. Reject nonpositive fixture dimensions and a width larger than pitch. Record the original allocation dimensions as well as the rectangle; merely checking a pitch against the width cannot prevent the last row from reaching outside the allocation.

For a subrectangle beginning at row r0 and column c0, compute the interior address as base+r0×P+c0×E. Its width is rectangle_columns×E, its height the number of selected rows, and the stride remains the full allocation's pitch. Validate the start, both extents and the end against the original logical shape before constructing this pointer. For a copy between two arrays, these checks must hold on each side separately; physical padding is not permission to expose unrelated data. Do not treat the two allocation pitches as interchangeable.

| Copy field | Unit and scope |
|---|---|
| Pointer | Allocation base or validated interior address |
| Destination pitch | Bytes between destination row starts |
| Source pitch | Bytes between source row starts |
| Width | Number of bytes copied from each row |
| Height | Number of rows copied |
| Copy kind | Actual source and destination memory locations |

The CUDA runtime `cudaMemcpy2D` contract requires width no greater than either pitch and prohibits overlapping memory areas. Passing a direction incompatible with the pointers is not a valid negative test. Prevent overlap or bad bounds at the caller; do not deliberately invoke undefined behavior on a live worker.

## Execute an independent representation fixture

Save the following as `pitch.py`. It uses five rows of seven unsigned 32-bit values, each distinguishable by row and column. The modeled physical pitch is forty bytes, while the logical row occupies twenty-eight bytes. This deliberately chosen padding makes a copy or kernel that treats the physical array as compact easy to detect. The scalar reference is independent of the offsets used to mutate the modeled allocation.

```python
import struct
ROWS, COLS = 5, 7
WIDTH, PITCH = COLS*4, 40
guard = b'\xd3' * (PITCH*ROWS)
buf = bytearray(guard)
raw = b''.join(struct.pack('=I', 100*r+c)
               for r in range(ROWS) for c in range(COLS))
for r in range(ROWS):
    buf[r*PITCH:r*PITCH+WIDTH] = raw[r*WIDTH:(r+1)*WIDTH]
flat = b''.join(buf[r*PITCH:r*PITCH+WIDTH] for r in range(ROWS))
assert flat == raw
assert all(buf[r*PITCH+WIDTH:(r+1)*PITCH] ==
           guard[r*PITCH+WIDTH:(r+1)*PITCH] for r in range(ROWS))
wrong = bytes(buf[:ROWS*WIDTH])
assert wrong != raw
for r in range(1,3):
    for c in range(2,5):
        p = r*PITCH + c*4
        struct.pack_into('=I',buf,p,999)
got = [struct.unpack_from('=I',buf,r*PITCH+c*4)[0]
       for r in range(ROWS) for c in range(COLS)]
expected = [999 if 1<=r<3 and 2<=c<5 else 100*r+c
            for r in range(ROWS) for c in range(COLS)]
assert got==expected
assert all(buf[r*PITCH+WIDTH:(r+1)*PITCH] ==
           guard[r*PITCH+WIDTH:(r+1)*PITCH] for r in range(ROWS))
print(f'logical row={WIDTH} bytes, modeled pitch={PITCH} bytes')
print('tight-row negative control rejected; ROI changed 6 elements')
print('PASS: full content and row padding')
```

Executed locally with Python 3.12.16:

```console
$ python pitch.py
logical row=28 bytes, modeled pitch=40 bytes
tight-row negative control rejected; ROI changed 6 elements
PASS: full content and row padding
```

The choice of sentinel and the offset are synthetic. No CUDA hardware is implied to choose forty bytes as a pitch, nor is the byte count a measurement of GPU allocator overhead. The fixture proves only that the reference qualification catches a tightly packed interpretation where rows have padding, that a correctly addressed subrectangle affects the intended six elements, and that the explicitly initialized modeled padding remains intact.

## Reproduce the boundary on reserved hardware

Use a dedicated worker or an isolated job with a compatible device, tested driver and CUDA toolkit. Capture the executable build identifier, library version, device identity, allocation dimensions, data types and actual returned pitch. Limit all arrays to a small bounded size, check every runtime status, and arrange a finite job timeout. Do not begin with a full video stack or a customer's model.

Generate the fixture above on the host. Allocate a device array using `cudaMallocPitch` for seven 32-bit values and five rows. Verify the pitch can describe the logical fields and log it as returned. Initialize only the logical rectangle with a checked `cudaMemcpy2D` using the host width as source pitch, the returned device pitch as destination pitch, the logical width and the logical height. Copy back to a separate tight host destination using its own width as destination pitch. Compare every element with the input; check all five rows. If the device pitch happens to equal the logical width, repeat with a different bounded odd width to seek a distinguishable case. If padding still is not exercised, record that coverage separately rather than invent a difference.

Next implement a small kernel that computes a byte-addressed row pointer before casting to the element type. The bounds must be expressed in logical columns and rows. Use the same six-element edit as the model and compare the entire round-tripped rectangle, including untouched perimeter cells. Alternative device implementations can use an interior pointer and a validated rectangle copy. For each path, keep a separate expected vector. An incorrect row-base computation might change a neighboring row while still performing six total writes; a checksum of changed element count alone will miss that.

A stronger transfer control uses a second device allocation with its own independently returned pitch. Fill its logical contents with a different pattern, then copy just the chosen rectangle from the first allocation to the second. Validate both start positions and use destination and source pitches in the correct argument order. Read back both complete logical rectangles and compare with independently constructed references. Include a host-side crop from a padded host buffer using its own source pitch. Use no mapped region shared by the two device allocations.

Avoid reading uninitialized padding. If investigating explicit writes into padding, initialize the intended test storage under a separately validated allocation-size contract and use a suitable inspection method on the isolated allocation only. The scalar model checked its own synthetic padding; device-side canaries are not presumed accessible merely because a stride was reported.

## Separate transfer timing from logical work

A useful release record distinguishes bytes in the logical rectangle from bytes reserved in allocation or backing storage. Compute the former as width times rows and sum across accepted copies. Device memory consumption, alignment behavior and actual transfer transactions require observation; neither logical byte arithmetic nor the returned pitch establishes physical allocated bandwidth. Compare compact and pitched paths only where both produce equivalent output and operate on supported descriptors.

For asynchronous transfers the same layout checks apply, but submission is not completion. Use the documented stream and host-memory requirements, ensure source and destination lifetimes outlive completion, and explicitly synchronize or wait on a correct event before reusing host data or assessing the result. Record end-to-end latency as well as the interval used for copy measurement; a device timing interval can omit host staging and queue wait. The [CUDA event timing generation guide](/writing/cuda-event-timing-generation-qualification/) describes why reusing an event without a generation contract is another independent source of bad evidence.

Carry the acceptance tuple through the application integration: allocator and producing component, shape, byte stride, data type, nonzero origin, consumer stride interpretation, completion boundary, verified output. A library receiving a leading dimension in elements may require conversion from bytes; check divisibility and representability, and confirm that its layout and dimensional interpretation match instead of passing a byte pitch unchanged. The related [rocBLAS strided-batch layout guide](/writing/rocblas-strided-batch-layout-acceptance/) addresses another interface where stride and batch placement are first-class inputs.

Accept the new path only if full output and perimeter checks agree under each supported layout and the actual device's memory and correctness limits pass. On failure, stop the isolated workload, wait for outstanding operations before freeing either allocation, preserve the argument and result manifests, and restore the previously qualified copy/layout path. Changing alignment, cropping away a damaged row or accepting only a tightly packed case does not qualify the pitched path.

## Primary sources

- NVIDIA: [CUDA 12.8.1 Runtime API memory management](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__MEMORY.html).
- NVIDIA: [CUDA 12.8.1 C++ Programming Guide](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-c-programming-guide/index.html).
