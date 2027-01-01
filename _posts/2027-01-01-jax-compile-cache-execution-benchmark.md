---
layout: post
title: 'JAX: separate compilation, device transfer and accepted execution'
seo_title: 'JAX JIT Benchmark: Compilation and Synchronized Runtime'
description: Time a fixed JAX numerical kernel with explicit input placement, compilation
  accounting, synchronization and a same-precision reference.
summary: Keep compile, transfer, steady-state and complete workflow latency separate.
date: '2027-01-01T08:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/jax-compile-cache-execution-benchmark/
tags:
- JAX
- Python
- GPU
- JIT
- Benchmarking
content_type: How-to
domain: HPC application performance
application: JAX
app_family: scientific-computing
---

A JAX benchmark that stops the clock when a Python call returns can understate the time required to produce a numerical result. Compilation, transfer, accelerator execution and host-visible output are distinct phases, and a user-facing scientific workflow may pay all of them.

The JAX project's [benchmarking guide](https://docs.jax.dev/en/latest/benchmarking.html) and [asynchronous dispatch notes](https://docs.jax.dev/en/latest/async_dispatch.html) document device synchronization and the distinction between compilation and execution. This original staging fixture was run locally on January 1 using JAX/JAXLIB 0.5.3, NumPy 2.6.0 and a CPU-only context restricted to two available logical CPUs. All nine warm-result checks and the final host-visible result check passed at 524,288 input elements. No accelerator execution or production performance was measured.

## Specify the comparison boundary

Use an approved JAX/JAXLIB installation and matching GPU runtime, or a CPU-only environment if that is the intended baseline. Verify actual device selection with `jax.devices()`. Isolate each run in an allocated environment; do not accidentally benchmark a CPU fallback or force an accelerator visible outside your reservation.

Define the workload shape, dtype, inputs, output, number of reuses, and requested precision. JAX's default floating-point policy commonly differs from NumPy's defaults, so the script below deliberately uses float32 in both and does not infer that float32 is acceptable for every scientific workload. Record any matmul precision setting if using a matrix product.

## Measure with an explicit completion boundary

Save as `jax_stages.py`. The kernel combines a simple pointwise calculation and stencil; it is an illustrative workload, not a substitute for your production model.

```python
import time
import numpy as np
import jax
import jax.numpy as jnp
from jax import jit

@jit
def step(x):
    z = jnp.sin(x) + .25*x*x
    return .5*z[1:-1] + .25*(z[:-2]+z[2:])

x = np.linspace(-1, 1, 524288, dtype=np.float32)
z = np.sin(x) + np.float32(.25)*x*x
ref = .5*z[1:-1] + .25*(z[:-2]+z[2:])
print(jax.__version__, jax.devices())
start = time.perf_counter()
xd = jax.device_put(x).block_until_ready()
print("input_seconds", time.perf_counter() - start)
start = time.perf_counter()
yd = step(xd).block_until_ready()
print("first_call_seconds", time.perf_counter() - start)
times = []
for _ in range(9):
    start = time.perf_counter()
    yd = step(xd).block_until_ready()
    times.append(time.perf_counter() - start)
    np.testing.assert_allclose(np.asarray(yd), ref, rtol=1e-5, atol=1e-6)
print("resident_median_seconds", np.median(times))
start = time.perf_counter()
host = np.asarray(step(jax.device_put(x)))
print("host_to_host_seconds", time.perf_counter() - start)
np.testing.assert_allclose(host, ref, rtol=1e-5, atol=1e-6)
```

The first call includes compilation/cache lookup and execution, not a pure compilation timer. The last covers host input through a host-visible result using already warmed code. An additional cold-start trial in a fresh process is required to understand complete startup cost, and a persistent compilation cache can change that result. Report cache configuration and all environment and device versions.

## Understand the workload shape effect

A change in array shape or dtype can lead to another compilation and a different generated program. Build an input-size matrix representative of the real service or scientific pipeline; avoid benchmarking only one convenient fixed shape. Report fresh-process startup, compilation amortized over the actual number of invocations, warm device-resident latency, and full workflow time with transfers and serialization where applicable.

Do not add measured phases together when they overlap in the real system. Time the whole application for a throughput decision, with equal precision, accepted outputs, same batch size and resource costs. A kernel may be faster on an accelerator but less economical for small inputs that repeatedly pay transfer and compile overhead.

## Apply with explicit acceptance and rollback

Tolerances in the fixture test only the manufactured pointwise workload; derive real limits from a high-accuracy numerical baseline and the domain. For an asynchronous workload involving multiple concurrent requests, validate that result synchronization occurs at the correct service boundary. Preserve the previous verified implementation for unsupported shapes or numerical regressions. See [GPU benchmark reproducibility](/writing/reproducibility-is-not-gpu-correctness/) and [GPU allocation cost denominators](/writing/model-hpc-gpu-hour-cost-denominators/) for the broader acceptance controls.
