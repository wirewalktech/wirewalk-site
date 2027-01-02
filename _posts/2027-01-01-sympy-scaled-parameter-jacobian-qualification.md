---
layout: post
title: "SymPy inverse models: qualify scaled Jacobian columns before parallel fitting"
seo_title: "SymPy Jacobian Scaling: Parameter Order and Chain Rule Tests"
description: "Validate symbolic Jacobian column order, parameter/residual scaling and directional finite differences before accelerating scientific inverse-model optimization."
summary: "A native SymPy fixture detects a parameter-order error and omitted chain-rule scale factors hidden behind a plausible rectangular Jacobian."
date: "2027-01-01T20:36:14-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/sympy-scaled-parameter-jacobian-qualification/
tags: [SymPy, NumPy, Scientific Computing, Inverse Problems, Optimization, Numerical Methods]
content_type: How-to
domain: HPC application performance
application: SymPy
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

An inverse problem estimates material constants or physical parameters by matching a numerical model to observations. The calibration code may exploit symbolic Jacobians to replace finite-difference evaluations and accelerate repeated solver runs. Yet a Jacobian computed in physical coordinates can be wrong for an optimizer that works in scaled, reordered or transformed variables. The array has the expected dimensions, contains finite numbers and can drive an optimization that seemingly converges. Its directions and condition estimates may still describe the wrong coordinate system.

This guide covers that interface contract, rather than algebraic common-subexpression optimization. The [SymPy matrices documentation](https://docs.sympy.org/latest/modules/matrices/matrices.html) describes `Matrix.jacobian` on vector-valued functions and explicitly ordered variables; the [lambdify API](https://docs.sympy.org/latest/modules/utilities/lambdify.html) describes conversion to backend functions including NumPy. Both pages identified documentation version 1.14.0 when checked January 1, 2027. Construct symbolic expressions only from reviewed trusted inputs; lambdify generates Python code. The fixture below actually ran with SymPy 1.14.0 and NumPy 2.3.5, validating derivative values, not cluster fitting performance.

## Specify the solver coordinates as a numerical boundary

A physical residual vector F(p) of length m has a Jacobian Jp with m rows and n columns for n physical parameters p. The column ordering must match the ordered parameter vector used by the optimizer, not incidental alphabetical ordering or a separately sorted dictionary of symbol names. Its row ordering must match the residual vector and the corresponding observation identifiers.

Suppose the optimizer instead uses dimensionless z with p = Sz, where S is a diagonal parameter-scale matrix. It also weights each residual by a nonzero characteristic magnitude q, writing R(z) = D F(Sz), where D is the diagonal matrix with entries 1/q. The chain rule gives the transformed Jacobian Jz = D Jp S. For an affine transformation p = p0 + Sz, the offset changes the evaluation point but not the derivative of p with respect to z. For nonlinear parameter transformations such as logarithmic coordinates, replace S with the actual parameter-map derivative evaluated at z. Residual weights that depend on parameters require further derivative terms; constant weights are assumed here.

A transpose error is often detectable from a shape check, but a column permutation preserves a rectangular matrix's shape. Omitting the right multiplication by S can also leave the dimensions correct. Use named schema-like metadata to bind input scales and columns, residual weights and rows, and pass a validated coordinate vector to the numerical evaluator.

## Run an independent directional check

The fixture defines three synthetic responses from two physical variables. It evaluates their symbolic derivative using the correct parameter order, transforms to scaled optimizer coordinates, then compares against central finite differences of the actual scaled residual function. Two intentionally faulty Jacobians use reversed symbolic differentiation variables or omit the parameter scale. The errors are apparent even without an actual fitting iteration.

Save as `sympy_scaled_jacobian.py` in a private scratch directory. Use the documented SymPy/NumPy versions or record the actual versions and revalidate results. The response equations are purely constructed to provide unequal nonlinear and cross terms; they are not a calibrated physical model.

```python
import numpy as np
import sympy as sp

a,b=sp.symbols("a b")
f=sp.Matrix([a**2+3*b, sp.exp(a/2)-b**2, a*b])
f_num=sp.lambdify((a,b),f,"numpy")
j_num=sp.lambdify((a,b),f.jacobian((a,b)),"numpy")
wrong_num=sp.lambdify((a,b),f.jacobian((b,a)),"numpy")
scale=np.array([0.5,4.]); rscale=np.array([2.,1.,5.])
z=np.array([1.4,0.3])
def residual(q):
    return np.asarray(f_num(*(scale*q)),float).ravel()/rscale
def trans(j):
    return np.asarray(j(*(scale*z)),float)*scale[None,:]/rscale[:,None]
good=trans(j_num)
bad_order=trans(wrong_num)
bad_scale=np.asarray(j_num(*(scale*z)),float)/rscale[:,None]
h=1e-5; I=np.eye(z.size)
fd=np.column_stack([(residual(z+h*e)-residual(z-h*e))/(2*h) for e in I])
error=lambda j:np.max(np.abs(j-fd))
print(f"SymPy {sp.__version__}; NumPy {np.__version__}")
print(f"shape={good.shape}; reference max={np.max(np.abs(fd)):.6f}")
print(f"correct max error={error(good):.3e}")
print(f"wrong-order error={error(bad_order):.3e}; missing-chain error={error(bad_scale):.3e}")
assert error(good)<1e-8 and error(bad_order)>0.1 and error(bad_scale)>0.1
for v in (np.array([1.,-2.]),np.array([-2.,1.])):
    directional=(residual(z+h*v)-residual(z-h*v))/(2*h)
    assert np.allclose(good@v,directional,rtol=1e-8,atol=1e-8)
```

Actual local execution January 1, 2027 (ET):

```console
$ python sympy_scaled_jacobian.py
SymPy 1.14.0; NumPy 2.3.5
shape=(3, 2); reference max=9.600000
correct max error=9.601e-12
wrong-order error=1.244e+01; missing-chain error=7.200e+00
```

The finite-difference baseline evaluates the same residual function from its actual parameter coordinates; it is independent of the symbolic differentiation order and chain-rule handling. It is not independent of the scientific residual equations themselves, so this comparison does not prove the physical model. The two mixed-direction checks provide additional protection against evaluating only basis columns in an unintended coordinate convention.

In a more sensitive problem, finite differences need a justified step size. Make a step sweep at several representative interior points and verify an error regime appropriate to truncation and roundoff instead of copying the fixture's h value. Near constraints, branch discontinuities, non-smooth functions or singularities, use a derivative verification strategy appropriate to the differentiable region and model. An invalid finite-difference point does not prove the candidate derivative is wrong.

## Extend the contract to scientific optimization

Start with an immutable parameter schema and observation ledger. Record physical units, offset, scaling or nonlinear parameter map, active bounds, residual ordering and weights, derivative backend, symbolic expression/source digest and executable version. If parameters are reordered, explicitly reconstruct the Jacobian columns according to the optimizer's expected identifiers. If residuals are redistributed among MPI ranks or task workers, key their rows by the stable observation ID. Do not rely on task completion order.

For a small trusted science case, evaluate a set of selected parameter vectors and compare residuals to an independent known solution or previously verified simulation test. Then compare transformed symbolic columns and directions to finite differences with the identical residual evaluator and weighting. Include points with different parameter magnitudes and non-symmetric cross-couplings; tests at a symmetric or zero-valued point can conceal permutations. Test a deliberately swapped column or omitted factor and require the validator to reject it.

For production-like distributed inverse-model computations, validate local derivatives first and then the assembled operator. Test a vector with nonzero entries owned by several workers so that rank-local tests alone cannot hide broken cross-parameter terms. If computing a sparse Jacobian or Jacobian-vector product, preserve the map between structural nonzeros and the canonical row/column IDs. Do not discard a term solely because it is numerically zero at one test point; it can be nonzero elsewhere.

A qualification should also track the chosen fitting problem's observables, residual norm under the intended weighting, and parameter changes relative to the agreed test problem. A correct Jacobian is not sufficient for unique identifiable parameters: nearly dependent or weakly constrained columns can make an inverse problem ill-conditioned. Use appropriate numerical rank or sensitivity analysis in the chosen coordinates and independently assess physical identifiability. A faster optimizer that fits a different weighted objective or only moves one of several correlated parameters is not equivalent work.

## Budget derivative generation, evaluation and accepted fitting separately

A dense m-by-n float64 Jacobian has a payload of 8mn bytes. For m equal to one million and n equal to 32, a single matrix requires a modeled 256 MB (decimal), before residual vectors, derivative temporaries, copies or solver allocations. Materializing it independently on many workers can exceed the memory envelope; a supported block or operator form may avoid storing the entire matrix. Distribution changes may require an additional data movement or reduction stage for the optimization algorithm.

Measure symbolic preparation/lambdify time, derivative evaluation, residual assembly, operator application or linear solve, memory high-water marks and total accepted fitting wall time. Compare at fixed observation sets, parameter map, weights, tolerance, start points and solver backend. Count completed fits only if they meet the numerical and scientific validation gates. A change to coordinate scaling can improve or degrade optimization conditioning; compare it as a declared mathematical treatment, not a hidden performance knob.

Promote a generated derivative only after correct order, units and chain-rule behavior are established against independently evaluated directions and accepted scientific residuals. Preserve the previous reviewed derivative/evaluator bundle and coordinate schema. If any candidate fails, rerun with that earlier accepted bundle and quarantine the conflicting generated result. Do not substitute an unverified derivative merely because its final reported optimization status is successful.

## Related engineering guides

- [SymPy common-subexpression kernel qualification](/writing/sympy-lambdify-cse-scientific-kernel-qualification/) addresses execution optimization of reviewed symbolic expressions.
- [PETSc SNES nonlinear branch and Jacobian acceptance](/writing/petsc-snes-nonlinear-branch-jacobian-acceptance/) addresses a separate full solver convergence boundary.
- [NumPy least-squares parameter and observable acceptance](/writing/numpy-lstsq-rank-physical-observable-acceptance/) examines rank and physical interpretation.
- [HPC Applications](/applications/) and [Reference Library](/library/) connect scientific software and HPC architecture.
