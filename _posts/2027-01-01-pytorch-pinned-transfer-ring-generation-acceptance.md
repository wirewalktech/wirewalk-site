---
layout: post
title: "Prove pinned-memory transfer rings do not recycle in-flight GPU data"
seo_title: "PyTorch Pinned Memory: Async Copy Ring Lifetime and Host Backpressure"
description: "Use per-slot generation identifiers and CUDA completion events to validate pinned host buffer reuse, correctness and memory headroom."
summary: "A bounded staging procedure for asynchronous host-device pipelines that catches early refill and early host-read hazards."
date: "2027-01-01T19:31:30-05:00"
category: GPU Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/pytorch-pinned-transfer-ring-generation-acceptance/
tags: [GPU, PyTorch, CUDA, Pinned Memory, DMA, Inference, Benchmarking]
content_type: Technical guide
domain: GPU and accelerator systems
reference_topics: [accelerators, ai-training, ai-inference, software-environments, reliability, benchmarking]
---

A host-to-device pipeline with preallocated pinned memory and asynchronous copies can let the CPU prepare more work while a GPU processes earlier inputs. The unsafe implementation also lets the CPU overwrite the next transfer's source before the current transfer has finished reading it. The reverse direction has a corresponding trap: the request thread treats a destination tensor as ready while DMA is still writing it. Reusing a bounded pool of pinned slots needs an explicit ownership protocol, not just a configuration setting named nonblocking.

This method targets **PyTorch 2.9 on CUDA**. The [versioned Tensor.copy_ API](https://docs.pytorch.org/docs/2.9/generated/torch.Tensor.copy_.html) permits asynchronous host-device copying when requested. PyTorch's [CUDA semantics notes](https://docs.pytorch.org/docs/2.9/notes/cuda.html) describe streams, dependencies and page-locked memory, and the project's [pinning and nonblocking tutorial](https://docs.pytorch.org/tutorials/intermediate/pinmem_nonblock.html) demonstrates why mutating pinned sources or reading asynchronous CPU destinations prematurely is hazardous. The latter is a maintained tutorial, not a release contract. This article uses explicit completion for both directions regardless of whether a particular platform or transfer happens to block. It includes a CPU-executed ownership fixture and an unexecuted PyTorch/CUDA staging procedure. No copy throughput or hardware behavior was measured.

## The ring is a protocol, not just a list of tensors

Give each slot an input host tensor, a GPU working tensor, an output host tensor and an event downstream of all submitted work for that slot. Assign a monotonically increasing generation or another unique request identifier on fill. The CPU writes the input bytes while it owns the slot, submits the copy and relinquishes ownership. GPU work then reads and writes within the declared stream order. A final device-to-host transfer into the output slot precedes the completion event.

The next CPU interaction with the slot must wait for completion, inspect or hand off the result, and only then return the slot to the free list. If the consumer needs to keep the output independently, it must copy the result to separately owned storage or hold the slot until it releases it. This applies to supposedly read-only NumPy views of the output as well: a view references existing memory and cannot outlive the slot's ownership unless explicitly accounted for. The conservative design holds input memory until the entire operation completes, even if the input copy completed early. Independent input and output free lists with separate events could improve residency, but they would be a different protocol requiring additional checks.

Treat completion event identity and event generation as part of the ownership record. Re-recording a reusable event before the old slot holder is done can move the observed completion boundary. A slot event is recorded once per generation in the conservative ring below. A timeout or rejected request must not cause a host buffer to be reused before outstanding operations are completed. The safe recovery may require draining a process or replacing an unhealthy context rather than just adjusting a ring index.

## Verify the request ledger locally

This CPU-only state machine rejects an early refill, an early result release, a reused generation and a completion arriving from an earlier generation. It is an executed fixture for the management logic, not a model that predicts DMA order or latency. A production implementation must make its ownership transitions atomic with respect to submitting and consuming threads and connect completion to the actual stream event, not a guessed timer.

```python
class Slot:
    def __init__(self):
        self.state, self.generation = "idle", -1
    def fill(self, g):
        if self.state != "idle": raise RuntimeError("slot still owned")
        if g <= self.generation: raise RuntimeError("generation not increasing")
        self.generation, self.state = g, "host_ready"
    def submit(self, g):
        if (self.state,self.generation)!=("host_ready",g):
            raise RuntimeError("stale submission")
        self.state="device_owned"
    def complete(self,g):
        if (self.state,self.generation)!=("device_owned",g):
            raise RuntimeError("stale completion")
        self.state="host_result"
    def release(self,g):
        if (self.state,self.generation)!=("host_result",g):
            raise RuntimeError("unready result")
        self.state="idle"
def rejection(label,fn):
    try: fn()
    except RuntimeError as e: print(f"{label}: {e}")
    else: raise AssertionError("expected rejection")
s=Slot(); s.fill(0); s.submit(0)
rejection("early refill",lambda:s.fill(1))
rejection("early read/release",lambda:s.release(0))
s.complete(0); s.release(0)
rejection("reused generation",lambda:s.fill(0))
s.fill(1); s.submit(1)
rejection("old completion",lambda:s.complete(0))
s.complete(1); s.release(1)
assert s.state=="idle"
print("two generations: PASS")
```

Executed locally January 1, 2027 (ET):

```console
$ python pin_ledger.py
early refill: slot still owned
early read/release: unready result
reused generation: generation not increasing
old completion: stale completion
two generations: PASS
```

A stronger integration test records enqueue, completion observation, CPU consumption and release as distinct transitions. The expected successful-request count should match the count of released correct generations; missing, duplicate and stale generations must be separately accounted for. Measure canceled or abandoned work as such instead of increasing the completion count. A dropped operation can produce excellent throughput if the harness never checks the result ledger.

## A bounded two-slot CUDA staging procedure

Reserve one isolated named GPU through the approved scheduler, with the intended CPU placement and runtime. Pin the version, driver, device UUID, input format, number of input producers, and memory ceilings. Inspect the job's permitted CPU and memory configuration. Do not bypass an administrator's pinned-memory policies or attempt to increase process lock limits on shared infrastructure; if allocation fails, capture the exact error and stop. This procedure is small by design and is for initial correctness only. It allocates two 4096-element float32 inputs and two outputs on page-locked host buffers, along with two device buffers. Expected total pinned payload is 64 KiB excluding allocator and runtime overhead. Device buffers are allocated before their side stream uses them.

```python
import torch
assert torch.__version__.split("+")[0].startswith("2.9.")
assert torch.cuda.is_available()
N = 4096
src = [torch.empty(N,dtype=torch.float32,pin_memory=True) for _ in range(2)]
dst = [torch.empty(N,dtype=torch.float32,pin_memory=True) for _ in src]
buffers = [torch.empty(N,dtype=torch.float32,device="cuda:0") for _ in src]
streams = [torch.cuda.Stream(device=0) for _ in src]
events = [torch.cuda.Event() for _ in src]
pending = [None,None]
for stream in streams:
    stream.wait_stream(torch.cuda.current_stream(device=0))
def consume(i):
    g = pending[i]
    if g is None: return
    events[i].synchronize()
    expected = torch.arange(N,dtype=torch.float32) + g*8192
    torch.testing.assert_close(dst[i], expected*2, rtol=0,atol=0)
    pending[i] = None
for g in range(12):
    i = g % len(src)
    consume(i)
    src[i].copy_(torch.arange(N,dtype=torch.float32) + g*8192)
    with torch.cuda.stream(streams[i]):
        buffers[i].copy_(src[i],non_blocking=True)
        buffers[i].mul_(2)
        dst[i].copy_(buffers[i],non_blocking=True)
        events[i].record(streams[i])
    pending[i] = g
for i in range(len(src)):
    consume(i)
assert pending == [None,None]
print("12 submitted generations checked")
```

This loop uses stable buffer references in a single producer process; no output can remain in client code once consumed. The CPU arithmetic creates distinct exact values for all twelve float32 generations and checks the whole destination. It covers wraparound and a final drain. It waits on one slot only at reuse, permitting independently scheduled activity for the other slot without promising overlap. A library operation in the real pipeline may dispatch work on more than one stream. Confirm that every such use is downstream of the input transfer and upstream of the completion event. PyTorch documents side-stream ordering and allocator lifetime concerns, including when tensors are not kept alive; the explicit references and dependencies here are intentional.

Add a separate case with varying lengths, padding, and internally reused model outputs if that is the production path. Use bounded jitter in CPU production and result handling, but never implement a GPU negative control by writing a pinned source during active DMA. Undefined or racy behavior can produce seemingly correct output by chance. The negative controls belong in a ledger unit test or in a deliberate safe mock of event completion.

## Size the ring against real backpressure

Compute initial payload as the sum of input and output bytes per slot across each active process multiplied by the slot count. For multiple process replicas on one node, sum across their independent pools. Do not treat it as the total host memory commitment: pinned allocator retention, buffers held by data-loader workers and library staging, and the regular working set also consume memory. Record actual process and allocation accounting supported by the OS and framework, along with CPU affinity and NUMA locality. Avoid inferring page-lock totals from resident set size alone.

Benchmark equal valid workload populations across one, two and candidate deeper rings using the same input preparation, copy size, output consumption, model, shape mix and batch policy. Record service completion after synchronization and correctness, not CPU submission time. Separate the cost of CPU fill, waiting for free slots, copy/compute overlap under profiling, and waiting for destination consumption. Run cold startup separately from steady-state reuse. If the output consumer is slower than the device, an expanding queue is not proof that a larger ring adds throughput. Select the shallowest ring that passes correctness and sustained service targets within agreed pinned-memory and NUMA capacity. Roll back a failed experiment by retiring the staging process after safe drain and restarting with the known-good synchronous or shallow configuration; never unpin buffers with in-flight references.

See also [PyTorch data loader bottlenecks](/writing/pytorch-dataloader-bottlenecks-hpc-gpu-training/) for preprocessing, [GPU rank and CPU affinity](/writing/gpu-rank-affinity-contract/) for placement, and [CUDA Graph replay ownership](/writing/pytorch-cuda-graph-replay-buffer-contract/) for the distinct device-side static storage contract.

Related engineering method: [Qualify CUDA managed-memory prefetch without mistaking hints for residency](/writing/cuda-managed-prefetch-phase-handoff-admission/).
