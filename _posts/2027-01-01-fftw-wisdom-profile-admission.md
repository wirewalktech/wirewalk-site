---
layout: post
title: "Qualify FFTW wisdom before admitting a node image"
seo_title: "FFTW wisdom portability: startup and correctness acceptance"
description: "Use a known-answer DFT and wisdom-only plan request to qualify FFTW 3.3.10 planning caches across node images, layouts and CPU architectures."
summary: "Separate cache import, plan admission, numerical correctness and measured amortization when deploying FFTW planning profiles."
date: "2027-01-01T16:39:08-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/fftw-wisdom-profile-admission/
tags: [FFTW, FFT, SIMD, HPC, Numerical Libraries]
content_type: How-to
domain: HPC application performance
application: FFTW
app_family: scientific-computing
reference_topics: [applications, hardware, parallel-programming, benchmarking]
---

A spectral simulation can spend considerable time deciding how to compute a transform before it computes its first step. FFTW stores planning information, called *wisdom*, so an application can reuse work performed during a prior planner invocation. Wisdom is not a portable certificate that every transform on a new node is correct or fast. Treat it as a qualified deployment artifact, not a universal performance guarantee.

This method targets the double-precision FFTW 3.3.10 serial C interface. The local fixture below actually ran against FFTW 3.3.10 with SSE2 and AVX support in the Wirewalk execution environment; it is a correctness and planning-admission check, not a measured performance result or an HPC node-to-node compatibility test. The full application matrix remains to be run on the intended hosts.

## Define the profile before distributing it

FFTW accepts several levels of planner effort; a measured plan may overwrite its planning arrays. Planning rigor is part of the contract: a planning request with FFTW_WISDOM_ONLY will fail rather than silently measure when suitable wisdom is absent. Wisdom generated with sufficient rigor for a request may be accepted; the fact that a file can be imported is a different question from whether the requested plan exists. The [FFTW 3.3.10 tagged manual source](https://raw.githubusercontent.com/FFTW/fftw3/fftw-3.3.10/doc/fftw3.texi) discusses storage and the caveats of wisdom in sections 3.3 and 3.4 and planner flags in section 4.3.2; the 3.3.10 behavior used here was also exercised by the local fixture.

Record a profile key before launching a production-sized transform:

| Property | Why a separate profile or test is needed |
|---|---|
| Linked FFTW build, precision and optional threading implementation | Identical application versions can resolve different shared libraries. |
| CPU family, supported instruction sets and node image | Wisdom is tuned to an execution environment; even an accepted plan may no longer be optimal. |
| Dimensions, transform kind, direction and placement | A real-to-complex transform is not an interchangeable request for a complex-to-complex plan. |
| Strides, padding, batch distance and array alignment | Application layout determines the actual memory access problem; equal element counts are insufficient. |
| Thread count, CPU allocation, binding and planning rigor | Test the configuration actually used by the application separately from the serial fixture. |

Keep an immutable application manifest that connects an artifact digest to the key. Do not assume that a wisdom file from a login node is representative of all compute partitions. Never change an application's global or shared system wisdom files during acceptance.

## An executable admission fixture

Use a scratch directory visible to the two short-lived processes and owned solely by the caller. The example uses Linux, Python 3 and the installed double-precision FFTW C shared library; it needs no administrator privileges. Save the following as `fftw-wisdom-fixture.py`. The Python ctypes definitions use the published FFTW C ABI; this wrapper is not intended as a general production interface. It obtains an FFTW-allocated aligned buffer of exactly 16 complex numbers and releases every native resource.


```python
from ctypes import CDLL, POINTER, c_char, c_char_p, c_double, c_int, c_uint, c_void_p, string_at, addressof
import ctypes.util
import math
import pathlib
import sys

mode, path_name = sys.argv[1:]
path = pathlib.Path(path_name).resolve()
if mode not in ("generate", "verify"):
    raise SystemExit("usage: python fixture.py generate|verify wisdom-path")

# Double-precision FFTW 3 C ABI, one process and thread, Linux library lookup.
lib = CDLL(ctypes.util.find_library("fftw3") or "libfftw3.so.3")
lib.fftw_alloc_complex.argtypes = [ctypes.c_size_t]
lib.fftw_alloc_complex.restype = POINTER(c_double)
lib.fftw_free.argtypes = [c_void_p]
lib.fftw_free.restype = None
lib.fftw_plan_dft_1d.argtypes = [c_int, POINTER(c_double), POINTER(c_double), c_int, c_uint]
lib.fftw_plan_dft_1d.restype = c_void_p
lib.fftw_execute.argtypes = [c_void_p]
lib.fftw_execute.restype = None
lib.fftw_destroy_plan.argtypes = [c_void_p]
lib.fftw_destroy_plan.restype = None
lib.fftw_forget_wisdom.argtypes = []
lib.fftw_forget_wisdom.restype = None
lib.fftw_import_wisdom_from_filename.argtypes = [c_char_p]
lib.fftw_import_wisdom_from_filename.restype = c_int
lib.fftw_export_wisdom_to_filename.argtypes = [c_char_p]
lib.fftw_export_wisdom_to_filename.restype = c_int
version = string_at(addressof(c_char.in_dll(lib, "fftw_version"))).decode("ascii")
print("FFTW runtime:", version)

N, K = 16, 3
MEASURE, WISDOM_ONLY, FORWARD = 0, 1 << 21, -1
x, y = lib.fftw_alloc_complex(N), lib.fftw_alloc_complex(N)
p = None
try:
    if not x or not y:
        raise MemoryError("allocation failed")
    lib.fftw_forget_wisdom()
    if mode == "verify":
        p = lib.fftw_plan_dft_1d(N, x, y, FORWARD, MEASURE | WISDOM_ONLY)
        if p:
            raise RuntimeError("unexpected in-process wisdom")
        print("cold wisdom-only request: rejected")
        if not lib.fftw_import_wisdom_from_filename(bytes(path)):
            raise RuntimeError("wisdom import failed")
        p = lib.fftw_plan_dft_1d(N, x, y, FORWARD, MEASURE | WISDOM_ONLY)
    else:
        if path.exists():
            raise FileExistsError(path)
        p = lib.fftw_plan_dft_1d(N, x, y, FORWARD, MEASURE)
    if not p:
        raise RuntimeError("plan unavailable")
    # MEASURE may overwrite planning buffers; initialize AFTER planning.
    for j in range(N):
        phase = 2 * math.pi * K * j / N
        x[2*j], x[2*j+1] = math.cos(phase), math.sin(phase)
    lib.fftw_execute(p)
    errors = [abs(complex(y[2*k], y[2*k+1]) - (N if k == K else 0))
              for k in range(N)]
    if not all(math.isfinite(v) and v <= 1e-11 for v in errors):
        raise RuntimeError("known-answer DFT failed")
    print(f"{mode}: forward DFT known-answer PASS; n={N}, bin={K}, tolerance=1e-11")
    if mode == "generate" and not lib.fftw_export_wisdom_to_filename(bytes(path)):
        raise RuntimeError("wisdom export failed")
finally:
    if p:
        lib.fftw_destroy_plan(p)
    if x:
        lib.fftw_free(x)
    if y:
        lib.fftw_free(y)
    lib.fftw_forget_wisdom()
```

The complex input is a positive-frequency sinusoid with bin index 3. Because FFTW's forward transform uses the negative exponential convention and is unnormalized, the exact mathematical answer is a single amplitude of 16 at bin 3 and zero elsewhere. The fixture checks all complex output bins, including finite error, at a small absolute tolerance of 1e-11. Populate arrays after planning, not before, because a measured planner may destroy input data. Run separately on each intended image:

```bash
tmp=$(mktemp -d)
python fftw-wisdom-fixture.py generate "$tmp/profile" &&
  python fftw-wisdom-fixture.py verify "$tmp/profile"
```

Local executed output, Jan 1, 2027, from the exact fixture above:

```text
FFTW runtime: fftw-3.3.10-sse2-avx
generate: forward DFT known-answer PASS; n=16, bin=3, tolerance=1e-11
FFTW runtime: fftw-3.3.10-sse2-avx
cold wisdom-only request: rejected
verify: forward DFT known-answer PASS; n=16, bin=3, tolerance=1e-11
```

The rejected cold request is an expected negative control. The generator and verification run in separate processes; the verification clears process-local wisdom, tests the unavailable-plan case, imports the file and repeats the same plan and all numerical checks. None of these steps demonstrates superiority of a plan. In particular, another build could reject the cache outright or choose a different accepted plan.

## Expand it into an application acceptance matrix

Allocate a small dedicated batch job on each candidate CPU partition, load the expected immutable MPI/software environment, and establish the effective thread count before the first application planner call. Capture the actual path and checksum of the dynamic library, processor model and runtime version. Start from an empty private directory. Generate wisdom on each nominated architecture, then copy only the trusted artifact into the other candidates' private directories and request the identical configuration in fresh processes.

For a genuine application shape, add a second numerical gate: compare the candidate transform against a trusted reference or inverse round trip with its required normalization, and compare application-level invariants (for instance, the real field's expected Fourier symmetry). Agree norm tolerances and precision before collecting timings. An inverse round trip alone can mask a jointly wrong forward/inverse convention; include independently expected spectral content.

Only once those gates pass, record independently measured cold planning time, imported planning time and repeated execution time, under matched CPU affinity, layout, data size and thread count. Split initialization, plan acquisition and transform execution in the log. Cache may help one short job greatly and barely matter for a long-running solve. An approximate execution-count break-even follows from comparing total time:

`T = startup + planning + repetitions × time_per_transform`.

A saving in planning of P seconds and an execution penalty of E seconds per transform would be consumed after roughly P/E repetitions when E is positive. This is a modeled decision rule, not an observed timing. If both plans return acceptable results, measure representative repetitions before choosing; planner rigor by itself is not a performance ranking.

## Deployment and rollback

Promote the artifact only when the intended process can import it, admit the actual plan, pass the application's correctness test and meet an agreed end-to-end service target. Treat missing wisdom for a contract-critical transform as a diagnosable release mismatch. A permitted fallback to fresh planning must have its own bounded time budget and explicit logging; never silently classify a fresh plan as a cache hit. Do not overwrite a previously qualified profile in place, and do not accept arbitrary user-supplied wisdom files into a trusted application image.

Remove or retain the isolated scratch artifact according to the test evidence policy. For the example, cleanup consists of `rm -- "$tmp/profile"; rmdir -- "$tmp"` after preserving the desired manifest. Rollback on target nodes means selecting the previous qualified image/profile pair or the previously approved uncached path, not changing the underlying cluster policy.

## Related reading and primary references

- [SciPy FFT worker and spectral batch validation](/writing/scipy-fft-worker-spectral-batch-validation/) treats worker geometry and batched numerical correctness separately.
- [HPC Applications](/applications/) contains other scientific library and architecture acceptance methods.
- [FFTW 3.3.10 tagged manual source](https://raw.githubusercontent.com/FFTW/fftw3/fftw-3.3.10/doc/fftw3.texi); [FFTW 3.3.11 user manual (online edition)](https://www.fftw.org/fftw3.pdf), sections 3.3, 3.4 and 4.3.2; [planner flags](https://www.fftw.org/fftw3_doc/Planner-Flags.html), [wisdom caveats](https://www.fftw.org/fftw3_doc/Caveats-in-Using-Wisdom.html) and the [public API header](https://github.com/FFTW/fftw3/blob/master/api/fftw3.h) (online documentation and master header track newer code; the executed runtime was 3.3.10). See [official release notes](https://www.fftw.org/release-notes.html) for version history.

Related engineering method: [Qualify cuFFT caller-managed work areas for concurrent transforms](/writing/cufft-caller-managed-workspace-concurrency-qualification/).
