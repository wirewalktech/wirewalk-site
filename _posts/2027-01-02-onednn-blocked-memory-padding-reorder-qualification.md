---
layout: "post"
title: "Qualify oneDNN blocked memory layouts at custom-kernel boundaries"
seo_title: "oneDNN Memory Formats: Blocked Padding and Reorder Qualification"
description: "Validate oneDNN 3.8 tensor descriptors, padded capacity, layout propagation, custom operations and reorder overhead in CPU inference."
summary: "Test logical tensor identity separately from physical memory format, especially when blocked channels cross a custom operation or an external application interface."
date: "2027-01-02T03:31:25-05:00"
category: "AI Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/onednn-blocked-memory-padding-reorder-qualification/"
tags: ["oneDNN", "CPU", "Inference", "Tensor Layout", "Memory"]
content_type: "Technical guide"
domain: "CPU inference libraries"
reference_topics: ["ai-inference", "hardware", "parallel-programming", "benchmarking", "software-environments", "reliability"]
---

A CPU inference engine can select efficient internal layouts that differ from an application's ordinary array representation. The problem appears when integrating a custom activation, instrumentation layer or external postprocessor: the logical tensor still has the right dimensions, but physical layout and allocated size may differ. A pipeline that treats the backing pointer as densely packed channel-major data risks corrupting values silently. Conversely, inserting a reorder after every primitive can make an otherwise fast CPU path spend much of its time moving data.

This guide uses the documented memory model and layout propagation tutorial from [oneDNN 3.8](https://uxlfoundation.github.io/oneDNN/v3.8/dev_guide_understanding_memory_formats.html). It includes a locally executed pure-Python representation test and a procedure for a native CPU-engine qualification. No oneDNN library, CPU model, ISA dispatch or inference throughput has been measured here.

## Treat descriptors as executable interface boundaries

A logical tensor with dimensions N, C, H and W can inhabit different linear layouts. In plain NCHW the spatial width dimension varies fastest; in NHWC the channel dimension varies fastest. In blocked layouts the channel count can be rounded up to the implementation's block size and the padding may be physically present. The oneDNN memory formats guide illustrates that these padded elements affect both allocation size and custom operations. Calculate neither physical size nor offset from logical dimensions alone.

The application contract should keep separate:

- **Logical shape and data type:** the sequence of values and its valid indices.
- **Memory descriptor:** the exact representation and required extent of the execution argument, including layout and any padded dimensions.
- **Memory object and engine:** the descriptor and the actual allocation associated with the primitive.
- **External interface:** the application-owned plain format and the explicit conversion at its boundary.
- **Lifetime:** ownership of all input, intermediate and output memory until execution on the associated stream has completed.

The [3.8 propagation tutorial](https://uxlfoundation.github.io/oneDNN/v3.8/page_memory_format_propagation_cpp.html) shows how compute-intensive primitives such as convolution can choose a representation when initialized with the placeholder `dnnl::memory::format_tag::any`. That is a request for the primitive to choose the format, not a concrete layout to allocate or a promise about the chosen blocking. Query the actual primitive descriptor for its source, weight and destination descriptors. The selected format can depend on the primitive parameters and hardware. Do not assume that a label observed on one CPU or one implementation applies on another.

A following primitive can often use the predecessor's destination descriptor directly and avoid a reorder. Compose this only when the receiving primitive supports that descriptor. If the descriptors do not agree, allocate the correct destination and use a documented reorder, or use a different admitted primitive. The [reorder reference](https://uxlfoundation.github.io/oneDNN/v3.8/dev_guide_reorder.html) requires matching shapes and does not support implicit broadcasting. Test simple same-type reorders without attributes first; a conversion using quantization, scales or post-operations answers a different question and needs its own correctness reference.

## Model a tail that a dense custom operation would corrupt

Save as `blocked_tail.py`. This small host representation uses one batch, five logical channels, three spatial positions and a synthetic block size of four. It illustrates one blocked representation only, not an implementation of oneDNN or evidence that a particular runtime selects this layout. Values depend on both channel and position so an offset error does not go unnoticed.

```python
C, X, B = 5, 3, 4
Cp = ((C + B - 1) // B) * B

def idx(c, x):
    return ((c // B) * X + x) * B + c % B

logical = [100*c + x + 1 for c in range(C) for x in range(X)]
data = [0] * (Cp * X)
for c in range(C):
    for x in range(X):
        data[idx(c, x)] = logical[c*X + x]

def pack_plain(storage):
    return [storage[idx(c, x)] for c in range(C) for x in range(X)]

def pad_ok(storage):
    return all(storage[idx(c, x)] == 0
               for c in range(C, Cp) for x in range(X))

assert pack_plain(data) == logical and pad_ok(data)
incorrect = [v + 7 for v in data]
assert pack_plain(incorrect) == [v + 7 for v in logical]
assert not pad_ok(incorrect)
correct = data[:]
for c in range(C):
    for x in range(X):
        correct[idx(c, x)] += 7
assert pack_plain(correct) == [v + 7 for v in logical]
assert pad_ok(correct)
print(f"logical_elements={C*X} physical_elements={len(data)}")
print("PASS: layout round trip and zero-padding guard")
```

The host fixture ran locally and produced:

```console
$ python blocked_tail.py
logical_elements=15 physical_elements=24
PASS: layout round trip and zero-padding guard
```

The deliberate full-buffer operation gives the correct logical answers but violates the padding contract. This is a useful negative test because the visible output is insufficient evidence. In actual oneDNN code, implement the custom operation in a supported plain descriptor (using an explicit reorder boundary), a supported oneDNN primitive or another verified interface. Do not copy the example's hand-written index function into an unknown optimized format. The 3.8 documentation states that primitive execution assumes properly zero-padded inputs and guarantees properly zero-padded outputs; ordinary elementwise operations on all physical positions may violate that convention if the transformation of zero is nonzero.

## Test a real operator chain with two implementation choices

Run on a reserved nonproduction CPU worker. Pin the oneDNN version and build, CPU topology, available instruction capabilities, engine kind, compiler, thread runtime and placement. Confirm the operator support and the version of the headers and linked library. Use a bounded FP32 inference chain with a convolution followed by an activation and an optional pooling stage. Include a valid odd channel dimension, then separately test an aligned dimension; select input and convolution parameters such that output shapes and padding are verified.

Create user-format source and weights in plain descriptors with deterministic values; build an independent scalar reference for the small convolution and activation. Build the baseline using explicitly permitted plain memory descriptors. If the exact plain-layout primitives are unsupported by your engine, record that limitation and use a supported independently checked reference, not a substituted unexplained implementation. For the optimized variant, supply `format_tag::any` where the official tutorial recommends it and obtain the actual primitive descriptors before allocating.

Use `dnnl::memory::desc::get_size()` to size the allocation associated with each actual descriptor; this includes physical padding where applicable. Use descriptor equality to decide whether the source or intermediate needs a reorder, following the official C++ tutorial. Retain concrete selected descriptors for repeat trials. For each edge:

1. Check the intended logical shape and data type.
2. Compare the producer output descriptor with the next primitive's required input descriptor.
3. When they differ, allocate the expected destination descriptor and perform the corresponding supported reorder. For a custom plain-format operation, explicitly return to its required plain format.
4. Keep the source memory, destination memory and required intermediate buffers alive until execution has completed. Synchronize the execution stream before host inspection.
5. Reorder the final result to the declared plain interface and compare all valid elements with the reference at the same predefined tolerance.

Keep the logical and padded dimensions and size requirements in the test record. Inspect custom intermediate padding only where the concrete layout exposes sufficient documented information and the memory can safely be inspected. For an opaque or unfamiliar descriptor, do not infer offsets; route the custom kernel through a supported plain representation until a valid interface is demonstrated. Repeat with nonconstant values, odd channels and changed spatial dimensions. Never pass logical-size memory to a primitive that requires a larger descriptor as an experiment; reject the undersized allocation before execution.

For throughput measurement, compare the baseline and optimized chains at unchanged data type, shape, correctness tolerance, threads and admitted memory. Separate one-time primitive construction and allocation, input reorder, steady-state primitive execution and output reorder under synchronization. Count reorders and peak intermediate bytes as well as total correct results per second. Include reorder work inside any quoted end-to-end service latency. A claim about compute-only speed cannot substitute for this measurement.

## Admission and rollback

The production candidate must pass descriptor-to-allocation consistency and correctness at every supported external boundary. A custom operation that cannot establish valid padding for a blocked representation is not admitted to that path. A faster convolution that requires costly input and output reorders may still be acceptable for long chains with reuse; that decision depends on measured total work and actual residency, not a generic preference for blocked formats.

Retain both validated descriptor choices and the evidence for switching. When a CPU, oneDNN build, shape bucket or custom plugin changes, re-create the descriptors and re-run correctness before accepting the new performance result. On mismatch or allocation failure, stop the isolated run, synchronize the stream where safe and retain the failing descriptor/shape record. Roll back to the last validated chain or a supported explicit plain conversion boundary rather than patching the buffer extent or assuming zero padding. If rollback adds transfers, recheck the latency budget.

The [Linux AMX dispatch qualification](/writing/linux-amx-xstate-permission-library-dispatch-acceptance/) addresses a separate CPU execution capability gate. The [ONNX Runtime I/O binding guide](/writing/onnxruntime-io-binding-device-transfer-qualification/) provides complementary context on explicit application/runtime buffer boundaries.

## Primary sources

- oneDNN 3.8: [Understanding memory formats](https://uxlfoundation.github.io/oneDNN/v3.8/dev_guide_understanding_memory_formats.html).
- oneDNN 3.8: [C++ memory format propagation tutorial](https://uxlfoundation.github.io/oneDNN/v3.8/page_memory_format_propagation_cpp.html).
- oneDNN 3.8: [Reorder](https://uxlfoundation.github.io/oneDNN/v3.8/dev_guide_reorder.html) and [C++ memory descriptor API](https://uxlfoundation.github.io/oneDNN/v3.8/struct_dnnl_memory_desc-2.html).
