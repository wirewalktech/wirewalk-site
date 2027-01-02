---
layout: "post"
title: "rocFFT real transforms: qualify in-place Hermitian batch layout"
seo_title: "rocFFT in-place real FFT: qualify batch stride and Hermitian padding"
description: "Validate even and odd transform lengths, element-unit distances and real-to-Hermitian output capacity before admitting batched ROCm spectral workloads."
summary: "An executed address and direct-DFT fixture and an explicit target GPU procedure distinguish valid packed allocations from overlapping in-place batch layouts."
date: "2027-01-02T07:33:42-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/rocfft-real-inplace-batch-layout-qualification/"
tags: ["ROCm", "rocFFT", "FFT", "Memory layout", "Benchmarking"]
content_type: "Technical guide"
domain: "Accelerated spectral transforms and buffer validation"
reference_topics: ["accelerators", "benchmarking", "parallel-programming", "reliability"]
---

Batching real-valued Fourier transforms can improve the utilization of an accelerator during repeated short spectral operations. But a transition from out-of-place transforms to a shared in-place buffer changes the storage contract. The logical signal length and the storage pitch are no longer necessarily the same number of scalar elements. A system can report successful FFT execution while the application reads the next transform's spectrum from an incorrect offset or aliases an adjacent input signal. This is a correctness issue before it is a throughput issue.

The [rocFFT 1.0.32 real-data guide for ROCm 6.4.3](https://rocm.docs.amd.com/projects/rocFFT/en/docs-6.4.3/how-to/real-data.html) documents the supported real-to-Hermitian and inverse array-type combinations, including interleaved Hermitian output for an in-place forward transform. The [workflow guide](https://rocm.docs.amd.com/projects/rocFFT/en/docs-6.4.3/how-to/working-with-rocfft.html) explains stride and distance units, batch behavior and temporary overwrites. This qualification intentionally restricts itself to one-dimensional, contiguous logical inputs and interleaved Hermitian outputs, with identical outer byte spans in each batch. It does not derive a general bound for every valid rocFFT multidimensional or interleaved-batch plan.

## Derive storage in bytes, not by reusing the signal length

For an input of N real scalars, the nonredundant forward spectrum contains K = floor(N/2) + 1 complex elements. An interleaved complex element contains two scalars. In a contiguous single-buffer layout, provision 2K real scalar slots per transform even though only the first N scalar slots contain original input samples. The remaining slots are storage for the packed output, not additional samples to include in the transform. For even N, the pitch is N + 2 real scalars; for odd N it is N + 1. In a single-precision plan the scalar is a four-byte float.

For batch count B, a simple no-gap allocation therefore uses B × 2K scalar slots. The input and output stride are each 1 **in their own element units**, but their distances are different numerically: input distance 2K real elements, output distance K interleaved complex elements. Their corresponding byte distances are identical. If an engineer simply uses the same distance value for both plans, the second output begins at twice the intended byte offset, though that mistake might be invisible in a single-batch test.

For N=8 and B=3, the proposed physical envelope is:

```text
scalar slot:  0.........9  10.......19  20.......29
input:        x0......x7__  y0......y7__  z0......z7__
output:       k0 k1 k2 k3 k4  (each k is two scalar slots)
batch 1:                   k0 k1 k2 k3 k4
batch 2:                                k0 k1 k2 k3 k4
byte pitch (FP32): 40       40          40
```

For N=9 the physical envelope has the same ten-slot pitch because K remains 5. That does not make the two transforms interchangeable: their frequency grids, input sample counts, and conjugate symmetry rules differ. In an even-length transform, K−1 is the Nyquist bin and ideally has zero imaginary component for real input. In an odd-length transform the last retained bin is not its own conjugate; rejecting all imaginary values there would reject correct spectra.

The [rocFFT API reference](https://rocm.docs.amd.com/projects/rocFFT/en/docs-6.4.3/reference/allapi.html) defines the advanced layout description interface, where offsets, strides and distances express element counts in the corresponding input/output array types. Store both element-size and byte-distance fields in any allocator manifest; validate equivalence rather than comparing the naked numeric distances.

| Admission object | Required evidence |
|---|---|
| Plan | ROCm and rocFFT build, precision, direction, N, batch count, placement flag, array types |
| Buffer | Physical allocation identity, byte capacity, alignment suitable for precision, batch offsets |
| Layout | Input and output strides in their respective units, independent byte conversion, no output-batch overlap |
| Consumer | Reads K complex results per batch using output pitch, not N real samples |
| Completion | Checked submission and completed stream before readers use or recycle the allocation |

Any guard computed from the highest addressed element should use checked arithmetic; validate multiplication and addition before allocation. For a multidimensional plan or nontrivial strides, derive a separate address-set and physical-span proof. Overlapping input can be valid in some layouts, but output FFT instances must not overlap. The conservative no-alias envelope here is a policy for this one specific admission path, not a claim that all other layouts are unsupported.

## Reproduce a host-side planning gate

The local fixture below checks a narrow address envelope and computes direct DFT references for three distinct impulses. It is standard Python 3.12, not rocFFT code, and does not emulate library temporary storage, measure execution speed or establish GPU compatibility. Save it as `fft_layout_gate.py`.

```python
from cmath import exp
from math import pi

def gate(n, batch, rdist, cdist, capacity):
    bins = n // 2 + 1
    # Measure every interval in real scalar slots.
    intervals = [(b*rdist, b*rdist+n,
                  2*b*cdist, 2*(b*cdist+bins))
                 for b in range(batch)]
    ok = all(a == c and 0 <= a <= d <= capacity and b <= d
             for a,b,c,d in intervals)
    ok &= all(d <= e for (_,_,_,d), (e,_,_,_) in
              zip(intervals, intervals[1:]))
    return bool(ok)

for n in (8,9):
    bins = n//2+1
    good = gate(n,3,2*bins,bins,6*bins)
    tight = gate(n,3,n,bins,6*bins)
    wrong_units = gate(n,3,2*bins,2*bins,6*bins)
    short = gate(n,3,2*bins,bins,6*bins-1)
    assert good and not (tight or wrong_units or short)
    print(f'N={n} bins={bins} pitch={2*bins} capacity={6*bins}'
          f' good={good} tight={tight} wrong_units={wrong_units} short={short}')
    # Three distinct impulses: direct DFT versus closed form.
    for b in range(3):
        x = [float(b+1) if j == b+1 else 0.0 for j in range(n)]
        got = [sum(x[j]*exp(-2j*pi*k*j/n) for j in range(n))
               for k in range(bins)]
        want = [(b+1)*exp(-2j*pi*k*(b+1)/n) for k in range(bins)]
        assert max(abs(a-c) for a,c in zip(got,want)) < 1e-12
    print(f'N={n} closed_form_reference=PASS batches=3')
```

```console
$ python fft_layout_gate.py
N=8 bins=5 pitch=10 capacity=30 good=True tight=False wrong_units=False short=False
N=8 closed_form_reference=PASS batches=3
N=9 bins=5 pitch=10 capacity=30 good=True tight=False wrong_units=False short=False
N=9 closed_form_reference=PASS batches=3
```

The N=8 and N=9 cases show that the same allocated pitch correctly accommodates their different logical input lengths. A length-only pitch, a distance expressed in the wrong element units and a short final buffer fail the strict envelope. The direct reference uses three separate impulse identities, so simply replaying the first spectrum in every batch would not satisfy the subsequent native comparison.

It would be misleading to put unrelated long-lived metadata into the nominal padding slots and require it to survive. The workflow guide's section on overwriting non-contiguous buffers states that rocFFT may use space within the supplied buffers for temporary results even where the input/output element stride skips locations. This applies even to some out-of-place operations. Allocate separately owned metadata and keep an immutable host input copy when a later reference or retry must use the original values.

## Execute a positive native qualification inside an allocated GPU process

Use an isolated development allocation with a supported AMD GPU, the ROCm 6.4.3 development headers and libraries, and matching host/runtime compatibility. Pin the package or container revision, record the visible device identity and actual rocFFT version, and save the compiled program digest. The C++ program below is a proposed native check against the cited API; it was not compiled or run here. It submits only correct, bounded layouts, with three batches and two tiny lengths, and returns failure for any out-of-tolerance bin. Do not call rocFFT with the invalid candidates from the host gate.

```cpp
#include <rocfft/rocfft.h>
#include <hip/hip_runtime.h>
#include <cmath>
#include <complex>
#include <cstdlib>
#include <iostream>
#include <vector>

static void ck(rocfft_status s) {
    if (s != rocfft_status_success) {
        std::cerr << "rocFFT status " << int(s) << "\n";
        std::exit(2);
    }
}
static void ck(hipError_t s) {
    if (s != hipSuccess) {
        std::cerr << hipGetErrorString(s) << "\n";
        std::exit(2);
    }
}
static bool trial(size_t n) {
    constexpr size_t batches=3;
    size_t k=n/2+1, pitch=2*k, stride=1;
    std::vector<float> h(batches*pitch,0.0f);
    for(size_t b=0;b<batches;++b)
        h[b*pitch+b+1]=float(b+1);
    void* d=nullptr;
    ck(hipMalloc(&d,h.size()*sizeof(float)));
    ck(hipMemcpy(d,h.data(),h.size()*sizeof(float),
                 hipMemcpyHostToDevice));
    rocfft_plan_description desc;
    ck(rocfft_plan_description_create(&desc));
    ck(rocfft_plan_description_set_data_layout(
        desc,rocfft_array_type_real,
        rocfft_array_type_hermitian_interleaved,
        nullptr,nullptr,1,&stride,pitch,1,&stride,k));
    rocfft_plan plan;
    ck(rocfft_plan_create(&plan,
        rocfft_placement_inplace,rocfft_transform_type_real_forward,
        rocfft_precision_single,1,&n,batches,desc));
    rocfft_execution_info info;
    ck(rocfft_execution_info_create(&info));
    hipStream_t stream;
    ck(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));
    ck(rocfft_execution_info_set_stream(info,stream));
    size_t work_bytes=0;
    ck(rocfft_plan_get_work_buffer_size(plan,&work_bytes));
    void* work=nullptr;
    if(work_bytes) {
        ck(hipMalloc(&work,work_bytes));
        ck(rocfft_execution_info_set_work_buffer(info,work,work_bytes));
    }
    void* input[]={d};
    ck(rocfft_execute(plan,input,nullptr,info));
    ck(hipStreamSynchronize(stream));
    ck(hipMemcpy(h.data(),d,h.size()*sizeof(float),
                 hipMemcpyDeviceToHost));
    bool ok=true;
    for(size_t b=0;b<batches;++b) {
        double err=0;
        for(size_t j=0;j<k;++j) {
            double phase=-2*std::acos(-1.0)*double(j*(b+1))/double(n);
            auto ref=std::polar(double(b+1),phase);
            std::complex<double> got(h[b*pitch+2*j],h[b*pitch+2*j+1]);
            double delta=std::abs(got-ref);
            if(!std::isfinite(delta) || delta>1e-5) ok=false;
            if(std::isfinite(delta) && delta>err) err=delta;
        }
        std::cout<<"N="<<n<<" batch="<<b<<" max_finite_error="<<err<<"\n";
    }
    ck(rocfft_execution_info_destroy(info));
    ck(rocfft_plan_destroy(plan));
    ck(rocfft_plan_description_destroy(desc));
    if(work) ck(hipFree(work));
    ck(hipFree(d));
    ck(hipStreamDestroy(stream));
    return ok;
}
int main() {
    ck(rocfft_setup());
    bool eight=trial(8), nine=trial(9);
    ck(rocfft_cleanup());
    return eight && nine ? 0 : 1;
}
```

Save this target test as `fft_layout.cpp`. Within the allocated software environment:

```bash
hipcc --version
rocminfo
hipcc -O2 fft_layout.cpp -lrocfft -o fft_layout
./fft_layout
```

The 1e-5 absolute complex error gate is proposed for the small single-precision impulses only. It is not a universal scientific error budget. Record actual finite errors and exit status; never print invented timings or output. A native process failure, invalid plan status, synchronization failure or numerical discrepancy holds that version and placement path for further testing. On an error the isolated process exits; persistent production services need explicit resource-owning cleanup and retirement of unfinished generations.

The use of a caller-managed work buffer here isolates the transform's workspace from the data allocation. The required buffer size depends on the actual plan and hardware/software configuration, so record the queried value, not a constant inferred from data size. Keep it associated with that execution until synchronization. Separately provision workspace for simultaneous executions rather than sharing a mutable temporary buffer without a documented ownership contract.

## Qualify useful work and failure fallbacks

For a pipeline migrating from CPU or out-of-place FFTs, compare the same logical signal, windowing convention, precision, transform direction and scaling. Extend the test from impulses to constant input, alternating signs (even N), a deterministic nontrivial sinusoid and a round trip with explicit normalization. Compare all nonredundant bins, not just total spectral energy; energy alone can hide misplaced batch spectra or swapped frequency bins. Check inverse scaling explicitly using the actual plan; do not assume another FFT library's convention.

Repeat across expected batch counts and representative sizes rather than extrapolating from N=8 or 9. Record cold plan construction separately from steady-state FFT completion, transfer and postprocessing. Report accepted transforms per elapsed interval and accepted transforms per allocated GPU-hour; exclude failed or silently corrupted batch results from the numerator but retain their occupied resource time. Compare the total memory footprint including work buffers and retained original signals. Saving one output allocation does not automatically halve total device memory.

If the in-place admission fails, restore a previously qualified out-of-place path in a new isolated process and re-run its correctness gates. Do not modify a live plan description and recycle the same address catalog without invalidating its generation. A deployment should choose its fallback before scheduling long production ensembles, especially when multiple consumers depend on the original input.

See [cuFFT caller-managed workspace qualification](/writing/cufft-caller-managed-workspace-concurrency-qualification/) for another library's explicit workspace ownership problem and [rocBLAS strided-batch layout acceptance](/writing/rocblas-strided-batch-layout-acceptance/) for the related requirement to distinguish logical dimensions from physical stride.
