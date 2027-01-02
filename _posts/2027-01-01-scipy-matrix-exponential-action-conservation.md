---
layout: post
title: "SciPy matrix exponential actions: qualify conservation and time-grid identity"
seo_title: "SciPy expm_multiply: Matrix-Free Conservation and Time-Grid Tests"
description: "Validate sparse and matrix-free exponential actions, transpose conventions, trace hints, conservation and exact requested evaluation times before scientific propagation at scale."
summary: "A native SciPy fixture tests the action of a two-state conservative generator and detects an incorrect transpose or an endpoint-excluded time grid."
date: "2027-01-01T21:31:39-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-matrix-exponential-action-conservation/
tags: [SciPy, Matrix Exponential, Sparse Linear Algebra, Scientific Computing, Benchmarking]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

Scientific propagation often requires the action of the exponential of a constant linear operator on a state: for example, a simplified compartment exchange model, linear reaction network, or diffusion discretization. Explicitly constructing the dense exponential may be unnecessary and prohibitive for large operators. Sparse and matrix-free implementations can avoid storing that dense matrix, but their numerical interface still needs verification. A transpose convention, wrong adjoint or mislabeled evaluation time may return a plausible trajectory that fails the intended model.

The [SciPy 1.17.0 expm_multiply reference](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.linalg.expm_multiply.html) describes exponential actions, sequence parameters, result shape, and the optional trace hint. The [LinearOperator API](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.linalg.LinearOperator.html) defines abstract matrix-vector products and adjoint interfaces. The fixture below actually executed with SciPy 1.17.0 and NumPy 2.3.5. It verifies a two-state analytical model, not large sparse-operator performance or a distributed solver.

## Specify the linear evolution before comparing representations

Consider the column state vector x(t) and linear evolution dx/dt = A x for a time-independent operator. Its mathematical solution is x(t) = exp(t A)x(0). If the scientific problem instead has a time-dependent operator, nonlinear source, or a boundary condition that evolves during propagation, this fixed-operator exponential is not by itself that model. The time-invariant property and the interpretation of a state vector must be explicit.

In a closed mass-conserving exchange system with column state vectors, the sum of state components should remain fixed; this corresponds to column sums of A equal to zero. A row-vector formulation uses the corresponding transposed convention. For a transition model with nonnegative off-diagonal rates, negative populations are also inconsistent with the mathematical model except for numerical tolerance. Other operators may not conserve that sum at all, and some have different physical invariants; test only those justified by the discretization.

SciPy's action accepts a transposable linear operator and an input vector or matrix. A custom LinearOperator must provide the correct forward product and appropriate adjoint behavior; for complex operators an adjoint uses conjugate transpose, not a plain transpose. The algorithm is not a general operation for an arbitrary forward-only callback. The documented traceA parameter is a preprocessing/preconditioning hint: it permits an approximate trace, but supply a known trace where available for matrix-free operation to avoid relying on estimation. Do not infer an incorrect trace changes the intended mathematical operator or use a trace as a substitute for validating the actual products.

The sequence parameters have a distinct time convention. `endpoint=True` includes the stop value, whereas `endpoint=False` omits it and uses a different grid spacing. Two calls with the same num can therefore return identically shaped arrays evaluated at different physical times. Furthermore, a single action with no specified sequence corresponds to the supplied operator's exponential, so time units and any multiplication by t must be controlled to avoid applying the time factor twice.

## Execute a two-compartment oracle and negative controls

The fixture defines a two-state generator with forward transfer rates two and one in reciprocal time units and initial state [1,0]. Analytical relaxation approaches [1/3,2/3] with factor exp(-3t). Represent the generator both as a sparse array and as a LinearOperator with explicit forward and adjoint products. Compare both against the independent closed-form solution and conserved total mass. A negative transposes the generator; another returns the same count of samples using an endpoint-excluded sequence.

Save as `scipy_expm_action.py` in an approved private directory. It uses a tiny sparse array and no cluster or production data.

```python
import numpy as np, scipy
from scipy.sparse import csr_array
from scipy.sparse.linalg import expm_multiply, LinearOperator

A=csr_array([[-2.,1.],[2.,-1.]])
x0=np.array([1.,0.])
ts=np.linspace(0.,2.,5,endpoint=True)
expected=np.column_stack((1/3+(2/3)*np.exp(-3*ts),
                          2/3-(2/3)*np.exp(-3*ts)))
op=LinearOperator(A.shape,matvec=lambda v:A@v,
                  rmatvec=lambda v:A.T@v,dtype=float)
got=expm_multiply(op,x0,start=0.,stop=2.,num=5,endpoint=True,traceA=-3.)
explicit=expm_multiply(A,x0,start=0.,stop=2.,num=5,endpoint=True)
wrong=expm_multiply(A.T,x0,start=0.,stop=2.,num=5,endpoint=True)
off=expm_multiply(A,x0,start=0.,stop=2.,num=5,endpoint=False)
err=lambda a,b:np.max(np.abs(a-b))
mass=lambda v:np.max(np.abs(v.sum(axis=1)-1))
print(f"NumPy {np.__version__}; SciPy {scipy.__version__}; times={ts.tolist()}")
print(f"matrix-free error={err(got,expected):.3e}; sparse error={err(explicit,expected):.3e}")
print(f"mass error={mass(got):.3e}; transposed mass error={mass(wrong):.3e}")
print(f"endpoint-excluded final-state error={err(off[-1],expected[-1]):.3e}")
assert err(got,expected)<1e-12 and err(explicit,expected)<1e-12
assert mass(got)<1e-12 and got.min()>=-1e-12
assert mass(wrong)>.1 and err(off[-1],expected[-1])>1e-3
```

Actual local execution January 1, 2027 (ET):

```console
$ python scipy_expm_action.py
NumPy 2.3.5; SciPy 1.17.0; times=[0.0, 0.5, 1.0, 1.5, 2.0]
matrix-free error=2.220e-16; sparse error=2.220e-16
mass error=2.220e-16; transposed mass error=3.325e-01
endpoint-excluded final-state error=3.834e-03
```

The measured fixture differences are deliberately constructed. Transposing this particular column generator changes its conservation behavior, while the endpoint-excluded curve remains physically valid at its *own* times. The latter becomes wrong when labeled with the endpoint-included times. The purpose of the test is to separate numerical failure from a metadata error, not to claim all transpositions or time choices cause these specific magnitudes.

## Extend the proof to the scientific operator

Freeze the vector ordering, dimensions, physical units, spatial/boundary discretization, parameter values, precision, time scale and output grid. Pick a small physically meaningful model with an independently calculated solution, or assemble the sparse operator and compare to an accepted dense reference where memory permits. Include nonsymmetric couplings and multiple initial states so a symmetric example cannot conceal a transposition.

Before propagating, compare the custom matrix-free forward product to a sparse reference at several deterministic broad-support vectors. Check the adjoint identity using distinct test vectors and a complex inner product if appropriate. With a real small oracle, an ordinary dot product suffices. Exercise vectors with nonzero values near physical boundaries or distributed ownership boundaries; a callback that accidentally loses a neighbor contribution may pass on vectors supported far from those boundaries.

Then run a sequence containing a declared initial time and final time, and record the actual time-grid values next to each output. If passing the final state to another propagation interval, clarify whether the input vector represents an initial state at relative time zero or an absolute-time condition; do not reapply the earlier time advance. For a constant operator the semigroup relation is a useful additional consistency test between two-step and direct actions. Treat it as complementary to an independent model because a wrong but consistent operator could satisfy the same relation.

Compare both field errors and justified physical invariants at each requested time, including nonfinite values, positivity where meaningful and conservation with appropriate geometric weights for a nonuniform physical grid. Choose absolute and relative tolerances based on discretization and science needs, and include tests at larger horizons and near small components where cancellation may matter. For a matrix-free implementation spanning ranks or workers, verify the global vector ownership, transpose communication and output ordering. The SciPy interface itself is not a distributed runtime; a distributed application adapter requires its own verified implementation, compatible solver environment and communication evidence.

## Budget state histories and useful elapsed time

A dense n by n float64 matrix requires 8n² bytes of payload, so a system with one million unknowns would require 8 TB in decimal units for one dense matrix even before temporaries. Avoiding explicit construction of the exponential can reduce this representation overhead. It does not eliminate memory for sparse indices, operator workspace, forward/adjoint products or returned histories.

For multiple evaluation times T and K independent initial vectors, a retained real float64 history contains approximately 8TnK bytes of payload. For n=1,000,000, K=4 and T=101 the output alone is about 3.232 GB in decimal units before temporary arrays. These are modeled capacities, not observed memory use. If memory is restrictive, consider a validated reduced output cadence or a supported bounded-history workflow, preserving the required time identity and endpoint convention. Do not silently reduce output fidelity as a tuning shortcut.

Measure accepted complete evolution time, actual forward/adjoint product counts where supported, preprocessing/trace-estimation costs, peak memory and output I/O. Compare sparse and matrix-free candidates under identical model, input, precision and requested times. For a multi-rank adapter include communication time and slowest-rank timings. A lower matrix storage footprint does not guarantee faster elapsed propagation.

Retain a reviewed sparse/reference implementation and time-grid manifest. Reject candidates whose operator, adjoint, physical invariants or requested time identity cannot be established; rollback to the last accepted implementation and re-run the reference. Never promote an attractive speedup by relabeling a wrong endpoint or comparing only a final norm.

## Related engineering guides

- [SciPy stiff ODE ensemble qualification](/writing/scipy-stiff-ode-solver-ensemble-qualification/) covers time integration of a different class of model.
- [PETSc sparse preallocation and assembly](/writing/petsc-mpiaij-preallocation-assembly-qualification/) addresses sparse operator construction.
- [SciPy eigsh shift-invert validation](/writing/scipy-eigsh-shift-invert-eigenspace-acceptance/) explains independent numerical checks of another sparse operation.
- [HPC Applications](/applications/) and [Reference Library](/library/) connect scientific numerical workflows.
