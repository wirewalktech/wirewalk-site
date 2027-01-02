---
layout: post
title: "Certify rocBLAS strided-batch matrix layout before GPU GEMM comparisons"
seo_title: "rocBLAS Strided Batched GEMM: Leading Dimension and Guard Tests"
description: "Test column-major layout, padded leading dimensions, independent batch strides and beta accumulation before using AMD GPU batched-GEMM performance evidence."
summary: "An independent host oracle and bounded HIP staging probe detect plausible but wrong results caused by crossing padded matrix boundaries."
date: "2027-01-01T21:31:39-05:00"
category: GPU Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/rocblas-strided-batch-layout-acceptance/
tags: [AMD, ROCm, rocBLAS, GEMM, GPU, Numerical Correctness, Benchmarking]
content_type: Technical guide
domain: GPU and accelerator systems
reference_topics: [accelerators, parallel-programming, software-environments, benchmarking, reliability]
---

Many scientific and machine-learning operations can use a batched general matrix multiplication rather than one host-side launch per small matrix. A strided batch represents the matrices using an initial pointer and distance between matrix starts. The mathematical operation is unchanged only if the chosen shape, storage layout, leading dimensions and matrix strides reflect the actual buffers. A tightly packed synthetic GEMM benchmark can pass while a production layout with alignment padding consumes parts of a different member of the batch. Batch zero may even compute correctly.

This guide targets [rocBLAS 4.4.1 in ROCm 6.4.3](https://rocm.docs.amd.com/projects/rocBLAS/en/docs-6.4.3/what-is-rocblas.html), specifically the [Level-3 strided-batched GEMM API](https://rocm.docs.amd.com/projects/rocBLAS/en/docs-6.4.3/reference/level-3.html). The local fixture uses NumPy for independent arithmetic and storage indexing. The HIP/rocBLAS staging code is a documented recipe, not a reported accelerator execution. This discussion is limited to nontransposed FP32 operands and disjoint output regions; transposed, complex, reduced-precision, broadcast or aliased cases need their own explicit supported contract.

## Describe the buffer geometry before choosing the fast path

For each matrix member, GEMM computes C = alpha A B + beta C, with dimensions A m-by-k, B k-by-n and C m-by-n when operands are not transposed. rocBLAS uses the BLAS column-major storage convention. In a zero-based C/C++ flat buffer, the logical row i and column j of batch b are at b*stride + i + j*ld, where ld is the leading dimension of that operand. Both leading dimension and stride in the API describe element offsets, not byte offsets. Multiply by element size separately for allocation sizing and transfers.

The leading dimension is not the stride between batch matrices. Choose each independently from the actual representation. For a padded nontransposed A, the span reserved for all k stored columns can be lda*k elements even though only m rows of each column contain logical values. An additional alignment gap after each matrix can make strideA larger still. The output also has a leading dimension and stride; accidentally producing a tightly packed result in a padded output can corrupt guard regions or another batch.

Use this small layout to make the distinction explicit:

| Operand | Logical matrix | Leading dimension | Reserved column span | Batch stride |
|---|---:|---:|---:|---:|
| A | 2 by 2 | 3 | 6 | 8 |
| B | 2 by 3 | 4 | 12 | 14 |
| C | 2 by 3 | 4 | 12 | 14 |

The three batches have distinct values. Every padding and gap element is assigned a sentinel. The useful C payload contains six values per batch, but array allocation uses the declared stride times batch count. This intentionally contains the complete reserved region after the last matrix as well, making it straightforward to test guards. For very large dimensions, validate element products and byte-length arithmetic with appropriate overflow checks before allocating or passing arguments, and consult the release's supported integer interface. This fixture intentionally stays nowhere near those limits.

## Check an independent host-side layout oracle

The following locally executed fixture builds the three flat arrays using the intended indexing formula, extracts logical matrices using the expected independent geometry and computes C with NumPy. It then models an incorrect strideA equal to lda*k instead of the actual eight elements. The erroneous indexing remains within the allocated host buffer; the resulting numeric mismatch is the negative control. It never submits an invalid accelerator operation.

```python
import numpy as np
m,n,k,nb=2,3,2,3
lda,ldb,ldc=3,4,4
sa,sb,sc=8,14,14
sentinel=-999.
A=np.full(nb*sa,sentinel); B=np.full(nb*sb,sentinel); C=np.full(nb*sc,sentinel)
def get(buf,stride,ld,rows,cols,b):
    return np.array([[buf[b*stride+i+j*ld] for j in range(cols)] for i in range(rows)])
for b in range(nb):
    for j in range(k):
        for i in range(m): A[b*sa+i+j*lda]=1+b+2*i+j
    for j in range(n):
        for i in range(k): B[b*sb+i+j*ldb]=2+b+i+3*j
    for j in range(n):
        for i in range(m): C[b*sc+i+j*ldc]=b+i+2*j
want=C.copy(); wrong=C.copy()
for b in range(nb):
    expected=get(A,sa,lda,m,k,b)@get(B,sb,ldb,k,n,b)+get(C,sc,ldc,m,n,b)
    bad=get(A,lda*k,lda,m,k,b)@get(B,sb,ldb,k,n,b)+get(C,sc,ldc,m,n,b)
    for j in range(n):
        for i in range(m):
            want[b*sc+i+j*ldc]=expected[i,j]
            wrong[b*sc+i+j*ldc]=bad[i,j]
    print(f"batch={b}: C={expected.tolist()}, wrong-stride equal={np.array_equal(expected,bad)}")
guard=np.where(C==sentinel)[0]
assert np.array_equal(want[guard],C[guard])
assert not np.array_equal(wrong,want)
print("untouched guard elements:",len(guard))
```

Executed locally January 1, 2027 (ET):

```console
$ python rocblas_stride.py
batch=0: C=[[8.0, 19.0, 30.0], [19.0, 42.0, 65.0]], wrong-stride equal=True
batch=1: C=[[19.0, 36.0, 53.0], [34.0, 63.0, 92.0]], wrong-stride equal=False
batch=2: C=[[34.0, 57.0, 80.0], [53.0, 88.0, 123.0]], wrong-stride equal=False
untouched guard elements: 24
```

Batch zero is unaffected by the wrong stride because its starting address is the same. That makes it a useful check against a validation scheme that verifies only the first result. Sentinel values and batch-distinct values also expose accidentally reading padding or the wrong batch. The expected output's padding/gap entries remain unchanged. For an ordinary finite numeric fixture with deliberately small integer-valued operands and alpha and beta both equal to one, exact FP32 result values are representable. That does not establish bitwise agreement for larger, differently ordered or reduced-precision workloads.

## Reproduce the contract on an approved AMD GPU

Use an isolated supported ROCm 6.4.3 allocation and pin the GPU, driver, HIP compiler, rocBLAS library version, resolved shared library path, and application build. Capture the package artifacts and version using your approved environment tools rather than assuming the default install. The following C++ recipe fills the same storage pattern and computes an independent scalar-loop reference, then invokes the documented `rocblas_sgemm_strided_batched` operation. Alpha and beta are host scalars. The [rocBLAS reference](https://rocm.docs.amd.com/projects/rocBLAS/en/docs-6.4.3/reference/level-1.html) describes scalar pointer-mode selection with `rocblas_set_pointer_mode`; it is set explicitly before the call. The device synchronization and copy-back are outside the library enqueue boundary.

```cpp
#include <hip/hip_runtime.h>
#include <rocblas/rocblas.h>
#include <cstdio>
#include <cstdlib>
#include <vector>
#define HIP(x) do { hipError_t e=(x);if(e!=hipSuccess){ \
  std::fprintf(stderr,"%s: %s\n",#x,hipGetErrorString(e));std::exit(1);} }while(0)
#define BLAS(x) do { rocblas_status s=(x);if(s!=rocblas_status_success){ \
  std::fprintf(stderr,"%s: status %d\n",#x,(int)s);std::exit(1);} }while(0)
int main() {
    constexpr int m=2,n=3,k=2,nb=3,lda=3,ldb=4,ldc=4;
    constexpr rocblas_stride sa=8,sb=14,sc=14;
    constexpr float sentinel=-999;
    std::vector<float>A(nb*sa,sentinel),B(nb*sb,sentinel),C(nb*sc,sentinel);
    for(int b=0;b<nb;b++) {
        for(int j=0;j<k;j++)for(int i=0;i<m;i++) A[b*sa+i+j*lda]=1+b+2*i+j;
        for(int j=0;j<n;j++)for(int i=0;i<k;i++) B[b*sb+i+j*ldb]=2+b+i+3*j;
        for(int j=0;j<n;j++)for(int i=0;i<m;i++) C[b*sc+i+j*ldc]=b+i+2*j;
    }
    auto want=C;
    for(int b=0;b<nb;b++)for(int j=0;j<n;j++)for(int i=0;i<m;i++){
        for(int q=0;q<k;q++)want[b*sc+i+j*ldc]+=
            A[b*sa+i+q*lda]*B[b*sb+q+j*ldb];
    }
    HIP(hipSetDevice(0));
    float *da=nullptr,*db=nullptr,*dc=nullptr;
    HIP(hipMalloc((void**)&da,A.size()*sizeof(float)));
    HIP(hipMalloc((void**)&db,B.size()*sizeof(float)));
    HIP(hipMalloc((void**)&dc,C.size()*sizeof(float)));
    HIP(hipMemcpy(da,A.data(),A.size()*sizeof(float),hipMemcpyHostToDevice));
    HIP(hipMemcpy(db,B.data(),B.size()*sizeof(float),hipMemcpyHostToDevice));
    HIP(hipMemcpy(dc,C.data(),C.size()*sizeof(float),hipMemcpyHostToDevice));
    rocblas_handle h;
    BLAS(rocblas_create_handle(&h));
    BLAS(rocblas_set_pointer_mode(h,rocblas_pointer_mode_host));
    float alpha=1,beta=1;
    BLAS(rocblas_sgemm_strided_batched(h,rocblas_operation_none,
         rocblas_operation_none,m,n,k,&alpha,da,lda,sa,db,ldb,sb,
         &beta,dc,ldc,sc,nb));
    HIP(hipDeviceSynchronize());
    HIP(hipMemcpy(C.data(),dc,C.size()*sizeof(float),hipMemcpyDeviceToHost));
    bool ok=(C==want);
    std::printf("checked %zu elements including padding: %s\n",C.size(),ok?"PASS":"FAIL");
    BLAS(rocblas_destroy_handle(h));
    HIP(hipFree(da)); HIP(hipFree(db)); HIP(hipFree(dc));
    return ok?0:2;
}
```

Save as `stride_probe.cpp` in private scratch. In a correctly provisioned ROCm development environment the compiler and rocBLAS headers/library must resolve to the intended version. Add only the installation paths validated by your site if required.

```bash
hipcc --version
hipcc -std=c++17 -O2 stride_probe.cpp -lrocblas -o stride_probe
./stride_probe
```

A pass checks every allocated C element, including guards, and all HIP/rocBLAS status results. It is not a test of out-of-bounds memory safety outside those buffers. Do not intentionally submit bad strides or overlapping outputs to a real device. Reject the bad layout in a checked host manifest instead. Extend the native test with C preloaded using distinct numbers to verify nonzero beta and with a separate beta-zero baseline; a zero-initialized C with beta zero cannot detect certain accumulation mistakes. Cover rectangle orientation and explicit transposes separately and compute their storage requirements from physical, not logical, shapes.

## Make the timing comparison about correct work

For actual application tuning, preserve matrix distributions, alpha/beta semantics, dtype, layout, packing/unpacking, and the valid output ledger. Compare a properly implemented per-matrix baseline and a batched candidate with identical inputs, including end-to-end staging, packing, compute and validation. The arithmetic work of the accepted batch depends on the logical matrix sizes, not the allocated padded length. The overhead of moving or packing that extra memory is nevertheless real when the application's data path incurs it.

Use separate cold and warm timing, device-aware synchronization, and measured completed batches rather than host enqueue count. Compare resource limits, error/timeout outcomes and downstream numerical behavior. A small uniform batch does not establish all production geometry; verify each supported shape or explicitly qualified shape cohort. If a framework changes the physical storage convention, requalify the wrapper instead of copying rocBLAS parameters from another backend. Retain the known-good dispatch configuration and immutable input fixture; roll back a failed batched implementation by restoring the prior validated route in a new test process and checking the same guard and result ledger.

See [NumPy/SciPy fixed-solve BLAS qualification](/writing/numpy-scipy-blas-fixed-solve-benchmark/), [ROCm analysis methodology](/writing/amd-rocm-rocgdb-rocprofv3-gpu-analysis/) and [CUDA cooperative-grid launch qualification](/writing/cuda-cooperative-grid-residency-admission/). These address related numerical, platform and kernel-execution boundaries independently of strided-batch layout.

Related engineering method: [Qualify MIOpen convolution solutions before cache reuse](/writing/miopen-convolution-solution-admission/).
