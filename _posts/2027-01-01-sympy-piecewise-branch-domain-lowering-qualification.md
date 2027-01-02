---
layout: post
title: 'SymPy Piecewise: qualify physical branch domains before lowering numerical kernels'
seo_title: 'SymPy Piecewise and Lambdify: Inactive Branch and Threshold Validation'
description: Validate ordered symbolic conditions, domain-safe numerical lowering and boundary behavior with native SymPy and NumPy before vectorizing scientific kernels.
summary: A native Piecewise fixture catches an exception from an inactive expression, validates explicit masks and checks threshold classification.
date: "2027-01-01T22:36:16-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/sympy-piecewise-branch-domain-lowering-qualification/
tags:
- SymPy
- Piecewise
- Numerical Kernels
- Computational Mechanics
- Benchmarking
content_type: How-to
domain: HPC application performance
application: SymPy
app_family: scientific-computing
reference_topics:
- applications
- parallel-programming
- benchmarking
- reliability
---

Many simulation codes generate numerical kernels from symbolic expressions: a nonlinear constitutive response, table-free closure relation, contact state law or reaction-rate approximation. These models frequently contain piecewise branches, each meaningful only over a particular physical domain. Compiling or vectorizing the formula is useful for large ensembles, but evaluating an inactive branch can raise a floating-point exception or use an invalid mathematical argument even when its result is later excluded. A benchmark that catches only wrong final output can miss this fault, particularly if warnings are suppressed or a later compiler assumes all intermediate values are finite.

SymPy 1.14.0's [Piecewise documentation](https://docs.sympy.org/latest/modules/functions/elementary.html#piecewise) describes selection of the first branch whose condition holds and the result when no condition is satisfied. The [lambdify documentation](https://docs.sympy.org/latest/modules/utilities/lambdify.html) describes how symbolic expressions are converted to numerical functions, backend differences, and examples involving NumPy array versus scalar handling of Piecewise. The version header read at review was 1.14.0. The small native fixture below ran using SymPy 1.14.0 and NumPy 2.3.5: it checks a synthetic branch-selection contract and strict invalid-operation handling, not any actual constitutive model, accelerator kernel or cluster performance.

## The symbolic condition and the numerical evaluation schedule differ

Specify a Piecewise response as an ordered list of conditions and values. The symbolic meaning is not necessarily the evaluation schedule of a generated backend. An expression such as a square root on a nonnegative branch might be represented by an array operation that first computes the square root over the entire input and then selects the applicable values. The square root of a negative real value in NumPy can then emit an invalid-operation warning even where the selected final value is correct. Another backend, another generated expression or a scalar branch may handle this differently. Inspect and test the actual backend rather than assuming short-circuit behavior.

Take the synthetic law used here: output zero for values q at or below zero, square-root q for q above zero but below four, and output three at or above four. The discontinuity at four is intentional in the fixture so an incorrect threshold classification can be detected even if only values are inspected. It is not proposed as a physical model or a recommendation to introduce a jump into a closure. A real scientific law must use the reviewed physical continuity, differentiability and transition convention; if it should be continuous at a transition, use additional checks on branch membership, one-sided derivatives, integrals or conservation rather than relying on a difference in value alone.

This specific contract illustrates three distinctions. At q=-1 the middle branch is invalid but inactive. At a value immediately below four it is valid and active. At q=4 the final branch is active by the strict less-than condition of the middle branch. The upper branch's constant output is valid and deliberately distinct from the limiting middle-branch value. We also specify finite input only, rejecting NaN rather than allowing comparisons involving it to fall through to a default branch. This is an explicit staging policy, not a universal rule for every numerical model.

For ordered branches with overlapping conditions the first match wins. A generalized masked implementation should process masks in that order, subtract already assigned elements from later masks and assert complete coverage. If no condition matches, either preserve the symbolic result's semantics or implement a separately reviewed error/missing-value policy. Testing only broad-support values far from thresholds cannot reveal a boundary mismatch. Verify exact threshold constants, coordinate units, the real versus complex domain, signed zeros where meaningful, and input conversion/quantization before branching.

## Native fixture: symbolic oracle, eager lowering and explicit masks

Save the following as `sympy_piecewise_domain.py`, using a trusted handwritten symbolic expression. Do not pass untrusted symbolic input to lambdify: the documented mechanism generates executable Python. The fixture uses six float64 values and a separately evaluated symbolic reference. Convert each binary float to an exact rational before symbolic substitution so that the value immediately below four is not rounded to the boundary during the branch oracle. The negative control calls the generated NumPy function with invalid operations treated as exceptions. A masked implementation evaluates the middle expression only on the subset that needs it.

```python
import numpy as np, sympy as sp
q=sp.Symbol("q",real=True)
expr=sp.Piecewise((0,q<=0),(sp.sqrt(q),q<4),(3,True))
f=sp.lambdify(q,expr,modules="numpy")
x=np.array([-1.,0.,.25,np.nextafter(4.,0.),4.,5.])
vals=[]
for t in x:
    vals.append(float(expr.subs(q,sp.Rational(float(t))).evalf()))
oracle=np.array(vals)
def guarded(z):
    z=np.asarray(z,dtype=float)
    if not np.isfinite(z).all():
        raise ValueError("finite inputs required")
    y=np.zeros(z.shape,dtype=float)
    middle=(z>0)&(z<4)
    upper=z>=4
    y[middle]=np.sqrt(z[middle])
    y[upper]=3.
    return y
with np.errstate(invalid="ignore"):
    eager=f(x)
try:
    with np.errstate(invalid="raise"):
        f(x)
except FloatingPointError:
    fault="caught"
else:
    fault="not caught"
with np.errstate(invalid="raise"):
    got=guarded(x)
    wrong=guarded(np.array([np.nextafter(4.,0.)]))[0]
print(f"SymPy {sp.__version__}; NumPy {np.__version__}")
print(f"oracle={oracle.round(6).tolist()}; eager={eager.round(6).tolist()}")
print(f"strict inactive branch={fault}; masked error={np.max(np.abs(got-oracle)):.3e}")
print(f"boundary misclassification error={abs(wrong-oracle[4]):.6f}")
try:
    guarded([np.nan])
except ValueError:
    print("nan rejected")
else:
    raise AssertionError("nonfinite accepted")
assert np.allclose(eager,oracle) and np.allclose(got,oracle)
assert fault=="caught" and abs(wrong-oracle[4])>.9
assert guarded(4.).item()==3.
```

Actual local execution January 1, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 python sympy_piecewise_domain.py
SymPy 1.14.0; NumPy 2.3.5
oracle=[0.0, 0.0, 0.5, 2.0, 3.0, 3.0]; eager=[0.0, 0.0, 0.5, 2.0, 3.0, 3.0]
strict inactive branch=caught; masked error=2.220e-16
boundary misclassification error=1.000000
nan rejected
```

The vectorized function can return the correct finite array where invalid-operation handling is ignored for this deliberate fixture, but raises with strict handling. This is evidence for the specific SymPy/NumPy-generated function, not a universal claim that all lambdify backends evaluate all inactive branches. The explicit mask matches the symbolic oracle with normal roundoff and survives strict invalid handling because the square root is executed only on its admitted nonnegative domain. A one-step floating-point change from q=4 to its representable predecessor switches the selected branch and produces a one-unit output difference in this deliberately discontinuous model. Input nonfiniteness is rejected by the custom finite-domain contract.

The fixture uses strict NumPy error handling inside small test scopes instead of globally suppressing warnings in the numerical application. Treat an unexpected arithmetic fault as a validation defect, not a warning to filter out to improve end-to-end throughput. If production requirements include missing data, complex input, or defined behavior at infinity, establish and validate the corresponding model separately rather than reusing this finite-real mask as a universal implementation.

## Stage a real scientific expression without altering the running solver

Begin with the reviewed symbolic model, its exact expression revision, parameter units, input domain, physical thresholds, expected continuity and differentiation requirements. Preserve the symbolic branch order and the rules for any boundary conditions. Pin SymPy and the numerical backend version, numerical dtype, generated code revision, and precision of threshold constants. Admit only trusted model definitions from the controlled science workflow. Store the original branch formulation so a generated change can be traced back to it.

Construct a compact oracle dataset with explicit interior values in every branch, exact thresholds, representable neighbors immediately to either side at the intended dtype, zero and signed zero when applicable, and inputs excluded by policy. Include values near mathematical singularities or overflow domains only as small bounded tests whose admitted behavior is already specified. For a different backend that uses float32, choose representable neighbors in float32 rather than generating them at float64 and then silently casting. Test both equal and mixed-size arrays, including arrays where a branch has no active elements, scalars, and any documented shape/broadcasting contract. The example only models one independent scalar input; a multiparameter model needs coordinated broadcasting, parameter masks and branch priority tests.

For each test, compute an independent expected value with reviewed high-precision formulas or exact symbolic branch evaluation. Also capture independent branch identifiers or counts, finite-output validity, policy rejection counts and any derivatively related output used in the solver. If the model supplies force and tangent or energy and derivative, compare all required outputs using the correct smoothness assumptions. At a nonsmooth threshold one-sided derivatives or an explicit nonsmooth algorithm may be appropriate; an automatic differentiation result at that point is not necessarily the scientifically accepted tangent. Compare continuity and any jump conditions against the intended model, not against unrelated generic assumptions.

Inspect the actual emitted function or compiler representation and classify the evaluation mode: scalar short circuit, eager branch-array evaluation, masked evaluation, fused operation with safe inputs, or other documented schedule. A backend conditional selection primitive may still evaluate both branch expressions before selection. Do not infer a guard from the name of a selection operation. If designing a fused strategy, it may be possible to provide neutral safe inputs to inactive branch operations before computing them, but validate the complete expression and avoid introducing incorrect exceptions in active regions. An optimization such as extracting common subexpressions across branches could change when an operation is evaluated; qualification must cover the actual optimized emitted kernel, not only the original expression.

Test the original and optimized kernels in a bounded staging execution representative of actual branch distributions. Compare values, masks, invalid operations, observed convergence of the consuming solver, accepted time steps and precise output classification. For parallel execution preserve the same logical ownership of elements and parameters and include branches at partition edges. Localized data such as table fields and halo attributes must still refer to the same state after partitioning. No NumPy-generate test alone establishes behavior of a GPU or specialized just-in-time compiler. Test the specific backend, device and compiler version if considering that procurement or deployment choice.

## Decide with measured kernel and full-solver boundaries

A mixed-branch vectorized implementation may materialize temporary arrays for condition evaluation, branch values and selected outputs. Explicit indexing can incur mask creation, gathers, temporary buffers and scatter assignment. The traffic and intermediate memory may depend on active fractions and layout; a measured result on one branch-dominant vector cannot establish a general speed ranking. For n inputs, a float64 input or value vector has modeled payload of 8n bytes, plus masks and any temporary arrays; actual memory traffic may exceed payload substantially. A two-pass strategy might increase traffic but avoid invalid arithmetic or expensive evaluation on inactive elements. Measure rather than claim.

Time trusted symbolic construction/code generation separately from evaluation; record setup time, peak memory, active elements per branch, accepted outputs, warning/exception classifications and full solver wall time. Compare identical model formulas, threshold conventions, data precision, convergence criteria and batch sizes. Warm-up/JIT and repeated invocation may have different costs. For concurrent HPC execution hold resource allocation and thread policy fixed, use bounded test allocations, and include both predominantly single-regime and highly mixed inputs. Report accepted states per unit time with failed evaluations excluded from accepted work but retained in the failure ledger. Never suppress warnings or relax scientific checks solely to get a faster run.

Keep the last known accepted generated implementation and symbolic source available. Reject candidates that misclassify a threshold, evaluate invalid arithmetic contrary to the numerical contract, fail required tangent/force checks or mishandle absent branches. Revert to the validated scalar or masked implementation for the affected release and isolate code-generation or compiler differences with the smallest reproducing fixture. Promoting a kernel is justified by correctness on the physical domain and measured performance of the accepted model, not by a symbolic equivalence alone.

## Related engineering guides

- [SymPy common-subexpression elimination](/writing/sympy-lambdify-cse-scientific-kernel-qualification/) distinguishes symbolic generation cost from numerical kernel execution.
- [SymPy scaled-parameter Jacobians](/writing/sympy-scaled-parameter-jacobian-qualification/) covers derivative validation and parameter coordinates.
- [Numba parallel race qualification](/writing/numba-prange-race-correctness-thread-scaling/) illustrates the need to validate a compiled parallel operation separately from source-level intent.
- [HPC Applications](/applications/) and the [Reference Library](/library/) connect scientific kernel qualification workflows.
