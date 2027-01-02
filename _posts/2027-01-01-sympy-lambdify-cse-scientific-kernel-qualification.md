---
layout: post
title: "SymPy: qualify common-subexpression elimination in numerical kernels"
seo_title: "SymPy Lambdify CSE: Scientific Kernel Accuracy and Runtime Testing"
description: "Compare SymPy lambdify with and without common-subexpression elimination, independently check force and tangent derivatives, and measure setup versus evaluation."
summary: "Validate reusable expressions and numerical derivative identities before optimizing generated scientific kernels."
date: '2027-01-01T09:24:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/sympy-lambdify-cse-scientific-kernel-qualification/
tags: [SymPy, NumPy, Python, Computational Mechanics, Benchmarking]
content_type: How-to
domain: HPC application performance
application: SymPy
app_family: scientific-computing
---

Symbolic models often produce several coupled outputs that need the same nonlinear terms. In computational mechanics, energy density, an internal force and a tangent stiffness can share algebra. Evaluating the same expression repeatedly wastes arithmetic; extracting a repeated term can reduce that work, but generating an optimized numerical function also has a setup cost. A valid comparison must distinguish symbolic preparation and code generation from evaluation of a large batch. It must preserve the derivative relationships required by the solver, not merely match the optimized function to another computation using the same formulas.

SymPy 1.14.0's [`lambdify` documentation](https://docs.sympy.org/latest/modules/utilities/lambdify.html) documents its conversion from a symbolic expression to a numerical function using a backend such as NumPy, and its `cse` option for factoring repeated subexpressions. Enabling that option can incur extra function-generation work. The test below ran locally using SymPy 1.14.0 and NumPy 2.3.5 on Python 3.12.16; it validates a small numerical model, not accelerator or cluster performance. Only construct the symbolic expressions from trusted, controlled input; the routine generates executable Python code.

## Specify the physical identity

Consider a simple nonlinear spring-like energy depending on a scalar displacement. Let the geometric extension be the square root of the squared displacement and squared offset, minus a rest length. Use a quadratic and quartic potential with fixed coefficients. The model's internal generalized force is defined as the energy derivative with respect to displacement (not the negative external restoring force convention). Its tangent is the derivative of that internal force. Choose an offset strictly away from zero, so the square root is smooth on the fixture interval.

Freeze symbolic assumptions, variable order, backend, precision, units, parameter values and output shapes. Compute the three symbolic expressions once, construct two numerical functions with identical backend and options except for common-subexpression elimination, then evaluate the same array. Compare energy, force and tangent against the non-CSE candidate. Add central finite-difference checks against energy and force to detect derivative inconsistencies. In a real simulation, that comparison must also cover material-specific branches, singular points, constraint enforcement and the complete nonlinear solver convergence.

## Verify the coupled kernel

Save as `sympy_cse_gate.py`.

```python
import numpy as np
import sympy as sp

x,a,l0,k,c=sp.symbols("x a l0 k c", real=True)
u=sp.sqrt(x*x+a*a)-l0
energy=k*u**2/2+c*u**4/4
force=sp.diff(energy,x)
tangent=sp.diff(force,x)
expr=(energy,force,tangent)
baseline=sp.lambdify((x,a,l0,k,c),expr,"numpy",cse=False)
candidate=sp.lambdify((x,a,l0,k,c),expr,"numpy",cse=True)
grid=np.linspace(-0.75,0.75,301)
params=(0.8,0.7,2.0,0.4)
ref=np.asarray(baseline(grid,*params))
out=np.asarray(candidate(grid,*params))
assert ref.shape==out.shape==(3,301)
assert np.isfinite(out).all()
np.testing.assert_allclose(out,ref,rtol=1e-12,atol=1e-12)
h=1e-5
plus=np.asarray(candidate(grid+h,*params))
minus=np.asarray(candidate(grid-h,*params))
np.testing.assert_allclose((plus[0]-minus[0])/(2*h),out[1],rtol=1e-7,atol=1e-8)
np.testing.assert_allclose((plus[1]-minus[1])/(2*h),out[2],rtol=1e-7,atol=1e-8)
print(f"SymPy {sp.__version__}; NumPy {np.__version__}; points={grid.size}")
print("CSE vs baseline values: PASS")
print("energy/force/tangent finite-difference gates: PASS")
```

The actual local run produced:

```console
$ python sympy_cse_gate.py
SymPy 1.14.0; NumPy 2.3.5; points=301
CSE vs baseline values: PASS
energy/force/tangent finite-difference gates: PASS
```

Finite differences provide an additional numerical relationship check but are not an exact symbolic proof or independent material model. The chosen step and error bounds suit the smooth fixture. For a production model, vary the step over a stable region, use absolute error near zero and relative error away from zero, and reject parameter points outside the documented physical domain before evaluating. Preserve the exact precision and any branch/mask semantics.

## Measure setup and hot-path cost separately

Construct a workload using the same symbolic complexity and number of outputs as production. Time symbolic derivation and function generation separately in fresh processes. If textual docstring generation is material, keep that option fixed between candidates; SymPy exposes a `docstring_limit` parameter. Time repeated evaluations only after identical warm-ups with the same dtype, shapes, parameter set and allocation. Record values/s, per-batch latency, peak resident memory and the number of evaluations over which preparation cost must be amortized.

An architecture tradeoff is that fewer repeated operations need not imply less memory traffic. The NumPy backend can allocate intermediate arrays; a large shared term held for later expressions may increase the live working set. Try sizes spanning cache-resident and memory-bandwidth-limited arrays, and keep CPU affinity and memory policy fixed. Independently compare one process versus multiple processes sharing a fixed node core budget; do not assume the generated callable or backend schedules work across MPI ranks or accelerators. Avoid mixing function-generation time into a warm-only throughput claim. For a finite evaluation count, compare setup cost plus number of evaluations times the measured evaluation cost, including any relevant setup each worker repeats.

## Decision and rollback

Adopt the CSE candidate only when its derivative identities and application-level nonlinear convergence criteria pass, memory usage is acceptable and total workflow time improves for the intended evaluation count. Preserve the original symbolic expression, generated-function options, dependency versions and previous non-CSE path. If the candidate changes exceptional values, near-singular behavior or convergence, revert and inspect the input domain and intermediate arithmetic before modifying tolerances.

The [JAX compile/cache evaluation guide](/writing/jax-compile-cache-execution-benchmark/) illustrates a separate setup-versus-execution boundary, while [Numba loop correctness and scaling](/writing/numba-prange-race-correctness-thread-scaling/) covers parallel evaluation hazards rather than symbolic optimization. The local SymPy test does not establish a code-generation speedup or a GPU-supported workflow.

Related engineering method: [SymPy inverse models: qualify scaled Jacobian columns before parallel fitting](/writing/sympy-scaled-parameter-jacobian-qualification/).

Related engineering method: [SymPy Piecewise: qualify physical branch domains before lowering numerical kernels](/writing/sympy-piecewise-branch-domain-lowering-qualification/).
