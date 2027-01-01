---
layout: post
title: "Qualify ONNX Runtime I/O binding by the data that actually crosses the host boundary"
seo_title: "ONNX Runtime GPU I/O Binding: Host Transfers and Output Correctness Tests"
description: "Compare NumPy input/output with CUDA OrtValue binding and device-resident outputs, accounting for synchronization, shape, provider placement and real request latency."
summary: "Distinguish graph execution from unavoidable host-to-device and device-to-host movement before accepting an inference GPU optimization."
date: "2027-01-01T15:28:37-05:00"
category: AI Infrastructure
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/onnxruntime-io-binding-device-transfer-qualification/
tags: [ONNX Runtime, CUDA, Inference, GPU, PCIe, Benchmarking]
content_type: Technical guide
domain: AI serving architecture
reference_topics: [ai-inference, accelerators, benchmarking, hardware]
---

In a GPU inference pipeline the measured time around an execution call can include copying inputs and outputs between memory domains. When only the graph is timed after the inputs are already on the accelerator, the number may look substantially better. But if the deployed service actually accepts host buffers and returns host results, responsibility for the omitted transfers has simply moved to another code path. Conversely, a chained GPU preprocessing or postprocessing pipeline may pay for unnecessary host round trips that I/O binding can remove.

This guide targets the Python API of ONNX Runtime 1.22.0, using the exact [tagged implementation of the Python session and I/O binding interfaces](https://github.com/microsoft/onnxruntime/blob/v1.22.0/onnxruntime/python/onnxruntime_inference_collection.py) and the project's [I/O binding explanation](https://onnxruntime.ai/docs/performance/tune-performance/iobinding.html) (rolling explanatory documentation). The tag exposes binding an OrtValue as an input, specifying an output device, retrieving output OrtValues and explicit synchronization. The conceptual documentation explains why placement affects copies; those mechanisms are not claims of throughput or universal elimination of data movement.

**Evidence:** sources reviewed January 1, 2027. A NumPy fixture checked known outputs and boundary byte counts; no ONNX Runtime installation, CUDA device, or model was executed in our environment. Perform the following proposed experiment only on authorized staging hardware.

## Define three service boundaries before benchmarking

Keep the ONNX artifact and external data files, runtime release, execution providers, graph optimization, batch shape sequence, numeric format and postprocessing constant. Compare these boundaries separately:

- **Host in and host out:** an upstream component supplies NumPy arrays and consumes NumPy arrays. All movement needed to deliver those arrays counts.
- **Device in and host out:** the upstream GPU step owns a valid device input buffer; inference produces a result which the actual consumer must read on the CPU. Count any required producer completion and result movement.
- **Device in and device out:** upstream and downstream remain on the same accelerator, and there is a defined producer/consumer synchronization boundary. Here device residency can be a legitimate end-to-end optimization if downstream consumption is demonstrated.

Record the location of every buffer, which component owns it, its shape and element type, expected lifetime, and when it is safe to reuse. Note whether different GPUs are involved. Installing a GPU provider is not evidence that each operator actually executes there. Inspect graph execution-provider placement and transfer events with profiling; any CPU-assigned operators may need additional movement even if endpoints are on CUDA. Do not advertise a zero-copy graph merely because the returned tensor identifies as CUDA-resident.

## Build a correctness case before a performance case

The following fixture generates a tiny ONNX graph representing the elementwise operation `2*x+1` for a batch of three-feature rows. It uses float32, a variable first dimension, ONNX opset 13 and IR 8. Prepare a private staging directory with pinned compatible ONNX and ONNX Runtime GPU packages and the CUDA/cuDNN prerequisites for the installed package; do not install these into a shared base environment or production server. A GPU visible to the job and the intended CUDA execution provider are preconditions.

Save as `binding_probe.py`:

```python
import numpy as np
import onnx
from onnx import helper as h, TensorProto as T
import onnxruntime as ort

assert ort.__version__ == "1.22.0"
assert "CUDAExecutionProvider" in ort.get_available_providers()
graph = h.make_graph(
    [h.make_node("Mul", ["features", "scale"], ["scaled"]),
     h.make_node("Add", ["scaled", "bias"], ["score"])],
    "fixture",
    [h.make_tensor_value_info("features", T.FLOAT, ["n", 3])],
    [h.make_tensor_value_info("score", T.FLOAT, ["n", 3])],
    [h.make_tensor("scale", T.FLOAT, [1], [2.0]),
     h.make_tensor("bias", T.FLOAT, [1], [1.0])])
model = h.make_model(graph, opset_imports=[h.make_opsetid("", 13)])
model.ir_version = 8
onnx.checker.check_model(model)
onnx.save(model, "fixture.onnx")
session_options = ort.SessionOptions()
session_options.enable_profiling = True
session = ort.InferenceSession(
    "fixture.onnx", sess_options=session_options,
    providers=[("CUDAExecutionProvider", {"device_id": 0}),
               "CPUExecutionProvider"])
assert session.get_providers()[0] == "CUDAExecutionProvider"
for n in (1, 7, 2):
    x = np.arange(3*n, dtype=np.float32).reshape(n, 3) - 5
    expected = 2*x + 1
    host_result = session.run(["score"], {"features": x})[0]
    assert host_result.shape == expected.shape
    assert host_result.dtype == np.float32
    np.testing.assert_array_equal(host_result, expected)

    gpu_in = ort.OrtValue.ortvalue_from_numpy(x, "cuda", 0)
    io = session.io_binding()
    io.bind_ortvalue_input("features", gpu_in)
    io.bind_output("score", "cuda", 0)
    io.synchronize_inputs()
    session.run_with_iobinding(io)
    io.synchronize_outputs()
    gpu_out, = io.get_outputs()
    assert gpu_out.device_name().lower() == "cuda"
    actual, = io.copy_outputs_to_cpu()
    assert actual.shape == expected.shape
    assert actual.dtype == expected.dtype
    np.testing.assert_array_equal(actual, expected)
    print(n, x.nbytes, actual.nbytes)
print("profile", session.end_profiling())
```

Start from the isolated environment:

```bash
python binding_probe.py
```

The host copy at the final validation step is intentional and must be included when timing a host-output service. A data-dependent result shape can be bound to a device so the runtime allocates output storage for the actual shape. For a fixed known shape, an optional second experiment uses `OrtValue.ortvalue_from_shape_and_type` and `bind_ortvalue_output` with a correctly sized device tensor. Preserve that object until all operations using it are complete. Do not bind a smaller allocation to a larger result or retain a pointer after ownership has expired. Recreate bindings when shape or storage changes and use independently owned bindings for concurrent in-flight requests. The example uses new bindings each time deliberately.

A NumPy arithmetic test of the three row counts yields input and output sizes of 12, 84 and 24 bytes each. Those are logical payload sizes; the PCIe traffic, transfer setup, allocation and calling overhead may differ. The intentionally tiny example is a correctness and lifetime test, not a latency benchmark or proof of CUDA provider throughput.

## Measure the full request correctly

Benchmark after establishing shape and placement correctness. Use the production-sized static and dynamic cases separately, and retain the request mix (including tail shapes). Warm the engine and allocator for a declared number of requests before the steady interval. Measure cold initialization separately. Include producer synchronization at the start when required; ensure all device work relevant to the measured boundary completes at the end. For device-out measurements, time through a meaningful synchronized consumption or completion boundary rather than counting only work submitted to a stream.

Record latency distributions and complete-request goodput for each service class, not only total operations per second. Track CPU utilization, memory footprint, device-memory reservation, transfer volumes and execution-provider placement. Run a separate diagnostic profile to avoid attributing instrumentation overhead to the winning variant. Maintain end-to-end timings without each layer synchronizing unnecessarily. Report the real data preparation and postprocessing excluded from any graph-only measurement.

If the host path is slow, identify whether input conversion, copying, graph scheduling, unsupported operators or return materialization dominates. Measure the same precision and model output contract in every variant. For floating-point production models, apply shape and finite-mask checks before predeclared numerical tolerances and task-level decisions; the exact integer-like fixture does not justify an exact-bit comparison for general neural network inference.

## Acceptance and rollback

Accept device binding only where the deployed caller and consumer can prove buffer ownership, completion and correct outputs at representative load. Inspect failed requests, timeouts and fallback decisions. A faster graph with incorrect results, additional GPU allocations exceeding the node budget or hidden CPU fallback cannot meet acceptance. Preserve the host-array route as a separately tested baseline. A rollback should route to the previously qualified session and service path, allow outstanding GPU operations to complete before releasing their buffers, and repeat known-answer requests through the same upstream and downstream boundaries.

Related: [Inference engine workflow qualification](/writing/benchmark-the-workflow-before-picking-an-inference-engine/), [GPU memory allocator investigation](/writing/pytorch-gpu-allocator-oom-forensics/), and [service-class goodput](/writing/audit-inference-goodput-by-service-class/).
