---
layout: "post"
title: "Qualify CUDA virtual memory mappings before reusing an address"
seo_title: "CUDA Virtual Memory Management: Mapping and Access Qualification"
description: "Verify CUDA 12.8 address reservation, allocation granularity, access permissions and mapping generation lifetime before admitting reusable GPU arenas."
summary: "Separate address, backing allocation and access ownership, then test remapping with fresh-generation correctness checks and conservative retirement rules."
date: "2027-01-02T02:33:32-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/cuda-virtual-memory-map-access-generation-qualification/"
tags: ["CUDA", "GPU", "Virtual Memory", "Memory Allocation", "Reliability"]
content_type: "Technical guide"
domain: "GPU memory hierarchy"
reference_topics: ["accelerators", "hardware", "parallel-programming", "reliability", "benchmarking"]
---

A large GPU memory arena may need to present stable virtual addresses to the software that partitions tensors or scientific arrays while changing the physical backing as a workload grows or retires. CUDA's virtual memory management (VMM) API separates reserving address space, creating physical allocations, mapping allocations and granting device access. That separation makes allocation design more flexible but changes the correctness problem. A remembered address is not evidence that the same allocation, access permissions or data still exist at that address. An inference worker with a stale reference can publish plausible results for the wrong request.

This guide is scoped to single-process, single-device CUDA 12.8 Driver API operations, using the [archived Virtual Memory Management API](https://docs.nvidia.com/cuda/archive/12.8.0/cuda-driver-api/group__CUDA__VA.html). Multi-GPU grants, imported allocation handles, multicast objects, and sparse texture mappings are intentionally out of scope; they have additional constraints. The local experiment is a bounded host ownership-policy fixture, not an implementation of CUDA. Native CUDA operations and accelerator performance have not been measured.

## Distinguish four resources

Maintain separate ownership records for the address reservation, each allocation handle, each currently mapped range and its permitted devices. The CUDA 12.8 API requires a unified virtual addressing system for reservation; verify the device's virtual memory management capability before designing a pool around it. `cuMemAddressReserve` reserves virtual address space and returns an address; it does not allocate usable GPU memory. The reservation size and suggested address have host-page alignment requirements. `cuMemGetAllocationGranularity` uses the actual allocation properties to report minimum or recommended allocation granularity. Use the documented minimum for legality and record the recommendation separately if evaluating performance. Do not hard-code an assumed GPU page size or infer it from host system page size.

In this ordinary device-allocation case, `cuMemCreate` creates the allocation handle with the requested size and properties. It does not itself create an accessible pointer. `cuMemMap` binds the handle to previously reserved virtual space; the pointer and size must satisfy minimum granularity, the range must not exceed the allocation, and its offset parameter is required to be zero in this release. This is not a generic arbitrary-subrange allocator. `cuMemSetAccess` explicitly establishes access rights for the mapped address range. The mapping alone does not do that, even for the allocation's owner device. Confirm permissions using `cuMemGetAccess` with the correct location, not with an attempted unauthorized access.

| Resource | Evidence to retain | Wrong inference to avoid |
|---|---|---|
| Virtual reservation | Address, full reserved extent, alignment | Address is usable memory |
| Allocation handle | Properties, minimum granularity, size, generation | Handle alone is a pointer |
| Mapping | Base, exact extent and backing generation | Same base means same allocation |
| Access | Device location and readback flags per mapped region | Mapping grants access automatically |
| Work ownership | Outstanding submission IDs and completion boundaries | Host submission has completed execution |

A single allocation may have outstanding mappings as well as handle references; `cuMemRelease` does not guarantee physical memory reclamation while mappings or other handle references remain. The 12.8 API documents this explicitly. A mapped extent must be unmapped as the complete extent of that mapping; do not implement partial unmap of a larger prior mapping by slicing the pointer arithmetic. After successful unmap the space is again reserved. A subsequent map at that address needs a new access authorization. The API does not preserve data just because a new physical allocation is mapped to the former address.

## Screen the host ownership contract before allocating hardware

Save the following as `vmm_lifecycle.py`. The synthetic base and size are arbitrary units; this deliberately does not model real granularity, concurrency, device visibility or API behavior. It exercises the application rule that a ticket includes an address and a generation, and retirement waits for every operation registered against that ticket.

```python
# Application ownership policy; synthetic units, not a CUDA emulator.
class Slot:
    def __init__(self, base, size, granularity):
        assert base % granularity == size % granularity == 0
        self.base, self.size = base, size
        self.generation = 0
        self.live = None
        self.permitted = set()
        self.pending = set()
    def map(self, handle):
        if self.live is not None or self.pending:
            raise ValueError("busy")
        self.generation += 1
        self.live = handle
        self.permitted.clear()
        return self.base, self.generation
    def grant(self, device):
        if self.live is None:
            raise ValueError("unmapped")
        self.permitted.add(device)
    def submit(self, ticket, device, operation):
        if (ticket != (self.base, self.generation) or self.live is None
                or device not in self.permitted or operation in self.pending):
            raise ValueError("not admitted")
        self.pending.add(operation)
    def retire(self):
        if self.pending:
            raise ValueError("in flight")
        if self.live is None:
            raise ValueError("unmapped")
        self.live = None
        self.permitted.clear()

def reject(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("unsafe admission")

slot = Slot(64, 16, 8)
old = slot.map("allocation:A")
reject(lambda: slot.submit(old, 0, "first"))
print("mapped without access: held")
slot.grant(0)
slot.submit(old, 0, "write:A")
reject(slot.retire)
print("retire with pending work: held")
slot.pending.remove("write:A")  # only after real completion in hardware
slot.retire()
new = slot.map("allocation:B")
assert old[0] == new[0] and old[1] != new[1]
slot.grant(0)
reject(lambda: slot.submit(old, 0, "stale"))
slot.submit(new, 0, "write:B")
slot.pending.remove("write:B")
slot.retire()
print("same address, different generation: stale ticket rejected")
```

```console
$ python vmm_lifecycle.py
mapped without access: held
retire with pending work: held
same address, different generation: stale ticket rejected
```

The test detects three separate issues before touching a device: mapped-but-not-admitted, retirement while work remains outstanding, and a stale request whose address matches a newer allocation. The policy intentionally holds all access until explicit permission; a numerical pointer is never itself a ticket. The local result is an executed Python policy test, not evidence of native CUDA memory safety.

In a native implementation, concurrency must be serialized around admission and retirement. A lock protecting only the free list is insufficient if the admission thread can obtain a reference between a completion census and unmap. Hold the generation unavailable for new submissions, snapshot and drain every tracked work dependency, then retire. Track asynchronous errors and completion separately. An inaccessible context or failed completion is not proof of successful drain; quarantine the context rather than remapping a range of uncertain ownership.

## Build a bounded native acceptance test

On an approved staging device, pin toolkit 12.8, compatible driver and the exact GPU UUID. Begin with no external handles and a dedicated process/context. Use an ordinary cuMemAlloc device allocation control and one or two modest test extents (for example, cap the total at 64 MiB after capability and granularity checks). Do not allocate the entire device or deliberately hit out-of-memory. Record the device capability returned by querying `CU_DEVICE_ATTRIBUTE_VIRTUAL_MEMORY_MANAGEMENT_SUPPORTED`, the allocation properties and both granularity results. If any query is unsupported, hold the VMM feature and keep the ordinary allocation control.

The inventory commands below are proposed for staging, not run on a GPU during this article.

```bash
nvidia-smi --query-gpu=uuid,name,driver_version --format=csv
nvcc --version
```

In a small Driver API harness with an initialized context and checked return codes, use one fresh mapping at a time. The following is the call sequence, not a complete compilable CUDA program.

```text
query VMM capability and actual allocation granularity
round bounded allocation extent up to minimum granularity
cuMemAddressReserve(&base, reserved_bytes, selected_alignment, 0, 0)
cuMemCreate(&handle, mapped_bytes, &allocation_prop, 0)
cuMemMap(base, mapped_bytes, 0, handle, 0)
cuMemSetAccess(base, mapped_bytes, &location_access, 1)
cuMemGetAccess(&flags, &location_access.location, base)
verify access across selected mapped extent; publish ticket A
submit deterministic write and readback through ticket A
close new admissions; drain all tracked streams and verify results
cuMemUnmap(base, mapped_bytes)
cuMemRelease(handle)
create new handle and repeat map/access at retained reservation
publish ticket B only after new initialization and correctness checks
drain, unmap/release B, then cuMemAddressFree(base, reserved_bytes)
```

Use a power-of-two alignment accepted by the API that meets the actual minimum mapping granularity and host-page requirements. Reserve a size that matches all mapped extents, or explicitly track unused reserved intervals. If the requirements conflict with the bounded allocation budget, withhold the experiment. Check every call, including cleanup. On failure before admission, clean up only resources actually acquired, in reverse dependency order. Keep the allocation handle until retirement in this harness even though the API allows some earlier release patterns; that narrows the lifetime test. On failed unmap, failed synchronization or unknown outstanding work, stop and preserve the resource ledger; a dedicated process retirement under the operator's procedure is safer than reusing that arena.

For data correctness, use two asymmetric deterministic byte patterns, one per generation, with distinct salts and positions across each test extent. Compare the bytes independently after completion. For B, initialize the newly mapped backing explicitly; never assert fresh allocation contents before initialization. Retain the old ticket at the application layer and attempt admission without launching an invalid kernel. It must fail even though the address is identical. Test valid suballocation endpoints (allocator-level boundaries within the map) and reject overflow, zero-size and past-end requests before submission. Do not manufacture illegal GPU accesses to test an application guard.

Compare the same transfer and deterministic compute sequence with ordinary device allocations in identical context configuration. Distinguish reservation, physical creation, map, access publication, initialization, usable work, drain and release. These are different phases and not all costs scale with logical arena space. Count allocated bytes independently from reserved virtual bytes, and report observed free-memory changes only with clear scope and other consumers accounted for. Repeatedly move through a fixed bounded number of generations, retaining source inputs and output validation. Measure only correct and completed generations; report failed admissions and setup time separately instead of dropping expensive setup phases.

A promotion gate requires supported capability, checked alignment, explicit grants and readback, no stale admission, no incorrect result, a complete retirement ledger and repeatable useful-work measurements within the owner's predeclared thresholds. Unknown generation or access state is a hard hold even if the throughput is attractive. If setup overhead or failure recovery exceeds budget, disable the optional VMM arena in the next immutable process version and return to the validated ordinary allocation path. This procedure makes no claim of lower allocation latency, lower memory fragmentation or increased usable HBM.

## Related engineering guides

- [CUDA stream-ordered memory pool lifetime](/writing/cuda-stream-ordered-memory-pool-lifetime-acceptance/)
- [CUDA IPC export generation ownership](/writing/cuda-ipc-export-generation-ownership-acceptance/)
- [CUDA managed prefetch phase handoff](/writing/cuda-managed-prefetch-phase-handoff-admission/)
