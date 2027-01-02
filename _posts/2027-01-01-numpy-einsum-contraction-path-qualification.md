---
layout: post
title: "NumPy einsum: qualify contraction axes and intermediate memory"
seo_title: "NumPy einsum HPC: Contraction Path, Axis Identity and Memory"
description: Validate Einstein-summation axis identity, contraction order, partition and intermediate-memory assumptions before accepting scientific tensor performance.
summary: A native three-operand fixture detects axis transposition despite identical shapes, checks separate contraction and output-axis partitions, and models intermediate storage.
date: "2027-01-01T23:31:36-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/numpy-einsum-contraction-path-qualification/
tags:
- NumPy
- Tensor Contractions
- Linear Algebra
- Memory
- Benchmarking
content_type: How-to
domain: HPC application performance
application: NumPy
app_family: scientific-computing
reference_topics:
- applications
- parallel-programming
- benchmarking
- reliability
---

A tensor contraction is a compact representation of many scientific computations: orbital integrals, spectral transforms, covariances, constitutive models and tensor-network updates. A single line of NumPy can describe a result that requires many more arithmetic operations or a much larger intermediate array than another valid contraction order. The most dangerous optimization error is often not excess arithmetic, but a result with the expected shape and wrong physical indices. A fast operation is useful only if its output retains the agreed index identity, accumulation precision and partition semantics.

NumPy 2.3's [einsum reference](https://numpy.org/doc/2.3/reference/generated/numpy.einsum.html) documents explicit output subscripts and optimization choices; [einsum_path](https://numpy.org/doc/2.3/reference/generated/numpy.einsum_path.html) estimates contraction order and intermediates, including an optional limit in elements, not bytes. It can select an explicit path for reuse. The fixture below uses actual NumPy 2.3.5 on tiny integer arrays in a local CPU process; it is not a performance measurement, BLAS throughput test or GPU claim.

## The axis contract

For matrices A with axes i,k, B with k,l and C with l,j, the intended expression is T[i,j] = sum over k and l of A[i,k] B[k,l] C[l,j]. This example is mathematically a matrix chain but the same index reasoning extends to multidimensional tensors. Write the explicit expression as `ik,kl,lj->ij`. Include a label manifest from scientific terms and units to array dimensions. The output is i,j, not j,i. In a scientific case where both axes have an identical extent, a transposed result can preserve shape, dtype and overall norm. A symmetric synthetic test alone will miss this defect. Use an asymmetric test whose entries can be calculated independently.

Do not treat the input index list as a suggestion that the library infer physical axes from dimensions. Shared labels specify contractions or matching indices; repeated labels within an operand can also express diagonal selection. If array writers disagree about the dimension mapping, a valid-looking expression may compute a different operation. Record element units and ordering, particularly when a transpose was inserted for locality. Verify output component values or selected physical observables after every layout conversion.

Correct tensor partitioning also depends on index roles. Splitting an output axis into disjoint ranges allows the corresponding partial outputs to be concatenated in index order. Splitting a summed axis requires partial values to be reduced across the split, preserving the addition precision and full coverage of the shared index. Replicated operands needed by a partition are not additional contributions. A job retry must not add its partition twice. If several axes are partitioned, the manifest must identify every tile's output region and contracted extent: an output tile is complete only after every disjoint contraction range has been reduced. One rank's final shape is not proof of global completeness.

## Execute an asymmetric fixture and test both partitions

Save the following fixture as `numpy_einsum.py`. The small chosen integer values keep products and sums within int64; an independent nested Python-integer sum supplies the exact reference. The incorrect expression swaps i and j while keeping the result square. The fixture separately computes a partition by output row and a split of the contracted k axis. Path order is an output of this library invocation, not a promise that another release or workload will choose the same sequence.

```python
import numpy as np
a=np.arange(8,dtype=np.int64).reshape(4,2)
b=np.arange(12,dtype=np.int64).reshape(2,6)-3
c=np.arange(24,dtype=np.int64).reshape(6,4)%7
expr="ik,kl,lj->ij"
p,_=np.einsum_path(expr,a,b,c,optimize="optimal")
ref=np.array([[sum(int(a[i,k])*int(b[k,l])*int(c[l,j])
                   for k in range(2) for l in range(6))
               for j in range(4)] for i in range(4)])
out=np.einsum(expr,a,b,c,optimize=p)
bad=np.einsum("ik,kl,lj->ji",a,b,c,optimize=p)
partial=sum(np.einsum(expr,a[:,k:k+1],b[k:k+1,:],c)
            for k in range(2))
assembled=np.concatenate([np.einsum(expr,a[i:i+2],b,c)
                          for i in (0,2)])
print("NumPy",np.__version__)
print("path:",p)
print("same shape:",out.shape==bad.shape,
      "swapped-axis mismatches:",np.count_nonzero(out!=bad))
print("first row:",out[0].tolist(),"oracle equal:",np.array_equal(out,ref))
print("contracted-axis sum:",np.array_equal(partial,ref),
      "output-axis concatenate:",np.array_equal(assembled,ref))
print("left/right pair intermediate elements:",a.shape[0]*b.shape[1],
      b.shape[0]*c.shape[1],"final:",out.size)
assert np.array_equal(out,ref) and not np.array_equal(out,bad)
assert np.array_equal(partial,ref) and np.array_equal(assembled,ref)
```

Actual local execution January 1, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python numpy_einsum.py
NumPy 2.3.5
path: ['einsum_path', (1, 2), (0, 1)]
same shape: True swapped-axis mismatches: 12
first row: [113, 90, 81, 86] oracle equal: True
contracted-axis sum: True output-axis concatenate: True
left/right pair intermediate elements: 24 8 final: 16
```

The reported path begins by pairing operands 1 and 2, or B and C. Their pair result has 2 by 4 elements rather than the 4 by 6 elements from pairing A and B first. After the first pair, the remaining two operands are contracted. This simple arithmetic is deliberately separate from claims about measured peak memory. Twelve output positions differ under the axis swap although shape is identical. The two correct partition constructions reproduce the oracle element for element.

The integer test bypasses floating-point reassociation ambiguity. For floating inputs do not expect arbitrary contraction paths or reductions to be bit-for-bit identical. Set a scientific tolerance using the operation's conditioning, precision and accepted result, not a convenient fixed generic epsilon. Validate inputs that suffer cancellation and have strong dynamic range, not just monotonic positive values. Retain one higher-accuracy or independent reference on a manageable subset and report both absolute and scaled errors. If the contraction represents a quantity with a known conservation law, check the local and aggregate law separately; total conservation alone does not guarantee index identity.

## Govern intermediate storage before profiling

For the representative dimensions I=4, K=2, L=6, J=4, the two candidate pair outputs are I times L and K times J. An explicit full-size final result is I times J. Evaluate the corresponding products for the actual problem, and multiply each logical element count by the verified dtype's itemsize to obtain a payload estimate. For example, I=8192, K=64, L=32768, J=32 leads to a left-pair intermediate of 268,435,456 elements versus a right-pair intermediate of 2048 elements. For float64 alone those payloads are 2 GiB and 16 KiB. The final result is 2 MiB. These sizes are hypothetical arithmetic, not observed host or device allocations.

A path limit specified as an element count must be interpreted alongside input and output sizes, explicit output buffers, dtype promotion, strides, alignment, runtime scratch and co-resident work. It is not an absolute allocator limit. Some intermediates can remain live simultaneously, and noncontiguous operands may be packed by a computational routine. A path with small arithmetic intermediate may still have costly input access or unfavorable data movement; a path with a larger intermediate may amortize a later operation. Very high-dimensional expressions make exhaustive optimization potentially expensive, so separately budget planning time and actual contractions. Reuse an approved path only for the declared expression and compatible dimensions, then revalidate after changes in shape, precision, version, or operand representations.

Keep the path and a small machine-readable index manifest as part of the run artifact. Record whether timing includes index preprocessing, optimizer path search, operand materialization, layout conversion, data transfer and result serialization. Distinguish execution of a cached path from its initial discovery. Never compare an optimized cached run against an unoptimized run with extra setup included only in the latter. In a distributed cluster record data location and actual local memory high-water mark, rank maxima, relevant communication, spill or temporary storage, thread count and rank binding as well as local contraction elapsed time. Library documentation alone does not establish that a backend or optimized path uses a particular BLAS or accelerator in the deployed configuration.

## Preproduction procedure and admission

Start with an immutable input digest, exact dtype and axis names, explicit output expression and reference implementation. Use tiny asymmetric values as the first gate, then a realistic private synthetic shape with known scientific structure and a memory budget well below allocated limits. Obtain a path report on a copy of the input representation and estimate individual intermediate payloads. Hold the logical expression and accepted result constant while varying the path, layout, tile sizes and thread/rank placement. Constrain process concurrency and repeat the test at several allowed working-set sizes; abandon a proposed shape before allocation if its upper budget exceeds the approved limit. Do not deliberately provoke production OOMs or reset hardware.

Where sharding is required, first compare the unsharded result with the assembled partition output at manageable dimensions. Capture output tile or ID coverage, contracted index ranges, precision policy and the deterministic or nondeterministic reduction choices. Inject missing or replicated synthetic position IDs outside the computation and require the reducer to reject them. Then compare measured end-to-end time per correctly produced tensor component or scientifically complete update, with peak memory and any retained staging footprint. This is different from a kernel arithmetic-rate metric. If using NumPy on a CPU reference path and separately testing a GPU library, use the GPU library's own versioned API and isolate transfer and output completion; NumPy documentation does not supply compatibility or performance evidence for that second implementation.

A candidate fails admission when axis mapping, numerical tolerance, partition coverage, resource limit or completion evidence fails. Preserve the candidate path and discrepancy without publishing restricted array data. Roll back the path/partition change to the last validated environment and repeat the accepted reference checks. If the underlying numerical expression has changed, treat it as a scientific change rather than a performance optimization.

## Related engineering guides

- [NumPy reduction precision and layout](/writing/numpy-reduction-accumulator-layout-accuracy/) — accumulator and traversal precision.
- [NumPy and SciPy BLAS fixed solve](/writing/numpy-scipy-blas-fixed-solve-benchmark/) — reproducible library comparison and thread context.
- [MPI4py rank binding and reduction validation](/writing/mpi4py-rank-binding-reduction-validation/) — placement and distributed reduction evidence.
- [HPC Applications](/applications/) and [Reference Library](/library/) — scientific software and acceptance resources.
