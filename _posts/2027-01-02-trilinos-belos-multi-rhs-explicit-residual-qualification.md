---
layout: post
title: "Trilinos Belos: qualify every right-hand side with an explicit residual"
seo_title: "Trilinos Belos PseudoBlock GMRES: Multi-RHS Residual Acceptance"
description: "Separate preconditioned residual scaling, deflation quorum, true residuals and valid multi-right-hand-side work in Trilinos 17.2.1."
summary: "A local linear-algebra oracle exposes a left-preconditioned relative residual that passes while the original equation fails."
date: "2027-01-02T06:38:36-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/trilinos-belos-multi-rhs-explicit-residual-qualification/
tags: [Trilinos, Belos, Tpetra, GMRES, MPI, Numerical Methods, Benchmarking]
content_type: How-to
domain: HPC application performance
application: Trilinos
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, hardware, reliability]
---

An engineering ensemble may solve the same sparse operator for hundreds of different forcing vectors. Blocking those right-hand sides together can amortize parts of the linear algebra and communication. But a solver's native convergence estimate may be for a differently scaled or preconditioned equation, and an acceptance policy must specify whether every right-hand side is required. A job with a low reported residual or a promising total runtime is not equivalent to a job delivering a complete roster of valid solutions. This is especially important when testing solver builds, preconditioners or node layouts that alter reduction order or convergence history.

This procedure targets [Trilinos 17.2.1](https://github.com/trilinos/Trilinos/releases/tag/trilinos-release-17-2-1), specifically the release-pinned [Belos PseudoBlockGmresSolMgr](https://raw.githubusercontent.com/trilinos/Trilinos/trilinos-release-17-2-1/packages/belos/src/BelosPseudoBlockGmresSolMgr.hpp). That solver manager documents implicit and explicit residuals, default scaling choices, deflation quorum, and its loss-of-accuracy diagnostic. [StatusTestGenResNorm](https://raw.githubusercontent.com/trilinos/Trilinos/trilinos-release-17-2-1/packages/belos/src/BelosStatusTestGenResNorm.hpp) also describes selecting the residual kind, norm and scaling denominator. The approach is for a non-singular linear problem with independently accepted right-hand sides, not a substitute for application-specific null-space or conservation checks. No Trilinos solver was compiled or run here; the local execution is an independent mathematical control.

## Establish which residual is being tested

For A x_j=b_j, let r_j=b_j-A x_j be the original equation's explicit residual. GMRES may maintain a residual estimate from its iterative recurrence at much lower cost than constructing x and reapplying A at every step. With left preconditioning M_L^-1, the preconditioned equation has residual M_L^-1 r. A small norm of that vector does not establish a small unpreconditioned residual; scaling some components strongly can obscure the error most important to the original problem.

The selected Belos solver's documented default implicit scaling is the norm of the preconditioned initial residual, and explicit scaling uses the norm of the unpreconditioned initial residual. It supports choosing different denominators explicitly, including norm of RHS or no scaling. The implementation uses the two-norm for these GMRES tests. A warm-start candidate can have a much smaller initial residual denominator than a cold start, creating a different absolute acceptance requirement at the same relative setting. Preserve the initial vector and the scaling policy when comparing implementations. A preconditioned initial norm must also be interpreted as specific to the effective preconditioner.

The solver source explains that when left or split preconditioning is used, the relationship between implicit and explicit residuals can change. It attempts additional iteration if its convergence tests reveal a problem and may report loss of accuracy. Where no left preconditioner is used, it attempts to meet both residual tests, deferring the costly explicit check until the native test first suggests convergence. This is solver-specific behavior, not a general promise for every Belos method. Inspect the returned solution independently and record the return status and loss-of-accuracy flag. A recurrence-to-explicit discrepancy in the control below is not a claim that Belos incorrectly declares convergence.

Deflation quorum controls how many right-hand sides in the solver grouping must satisfy the convergence test. For an accounting contract requiring every right-hand side, use the documented all-required setting `-1` and maintain a per-column result ledger. Block sizing and deflation can change which operations run for which right-hand side; do not count a partially completed block as a complete ensemble. A global maximum statistic may be useful, but its scope must include every expected column with the same accepted denominator.

## Run a known-answer residual acceptance control

Take A=I and a toy inverse left preconditioner diag(1, 0.0001). Both are non-singular, but the left preconditioner attenuates the second component more strongly than the first. Use a zero initial vector and construct a candidate approximate solution x=(1,0.99) for b=(1,1). Its true residual is (0,0.01). A preconditioned relative metric is approximately 10^-6, whereas the original equation's relative metric is approximately 0.00707. The latter fails a 10^-4 criterion.

Add a nearly correct nonzero RHS and a zero RHS. The original relative ratio for a zero right-hand side is undefined; declare an absolute residual floor as part of the application contract rather than dividing by zero, or silently assuming a zero reported ratio. For the following toy, the gate is ||r|| <= max(atol, rtol*||b||), with atol=10^-8 and rtol=10^-4. This is an application-selected gate, not the Belos implementation's convergence expression.

Save this standard-library fixture as `belos_residual_fixture.py`. The candidates are deliberately supplied, not computed with GMRES. A physical PDE solver requires independently justified tolerances and an appropriate output observable; this toy only tests the acceptance arithmetic.

Local execution, January 2, 2027 (ET):

```python
from math import hypot
# A=I: exact solution x=b. Toy left inverse-preconditioner diag(1,1e-4).
def norm(x): return hypot(*x)
def residual(b,x): return tuple(bi-xi for bi,xi in zip(b,x))
def pre(r): return r[0],1e-4*r[1]
tol=1e-4
rhs=((1.,1.),(2.,0.),(0.,0.))
x=((1.,.99),(1.999999,0.),(5e-9,0.))
starts=((0.,0.),)*3
for j,(b,y,y0) in enumerate(zip(rhs,x,starts)):
    r,r0=residual(b,y),residual(b,y0)
    rel=norm(r)/norm(b) if norm(b)>0 else None
    native=norm(pre(r))/norm(pre(r0)) if norm(pre(r0))>0 else None
    # Application-defined gate: use the larger of absolute floor and relative term.
    limit=max(1e-8,tol*norm(b))
    relstr="undefined" if rel is None else f"{rel:.8e}"
    natstr="undefined" if native is None else f"{native:.8e}"
    print(f"rhs={j} preconditioned_rel={natstr} unpreconditioned_rel={relstr} "
          f"norm={norm(r):.8e} limit={limit:.8e} pass={norm(r)<=limit}")
    if j==0: assert native<tol and rel>tol
    if j==1: assert rel<tol
    if j==2: assert rel is None and norm(r)<=limit
assert not all(norm(residual(b,y)) <= max(1e-8,tol*norm(b))
               for b,y in zip(rhs,x))
print("One failing RHS rejects the complete result roster: PASS")
```

```console
$ python belos_residual_fixture.py
rhs=0 preconditioned_rel=9.99999995e-07 unpreconditioned_rel=7.07106781e-03 norm=1.00000000e-02 limit=1.41421356e-04 pass=False
rhs=1 preconditioned_rel=5.00000000e-07 unpreconditioned_rel=5.00000000e-07 norm=1.00000000e-06 limit=2.00000000e-04 pass=True
rhs=2 preconditioned_rel=undefined unpreconditioned_rel=undefined norm=5.00000000e-09 limit=1.00000000e-08 pass=True
One failing RHS rejects the complete result roster: PASS
```

The first RHS fails the original equation despite its small preconditioned ratio. The second and third pass their selected application gates; the third uses an absolute tolerance because relative scaling is undefined. The full roster is rejected because one required column fails. The measured numbers above are arithmetic for supplied synthetic vectors, not an observed Belos warning, iterative history, solver defect or benchmark.

## Instrument the real solver boundary

Use an approved small sparse operator with a known solution ensemble. Freeze all matrix and RHS IDs, map identity, scalar precision, exact initial guesses, MPI rank/thread settings, preconditioner source and setup/reuse policy. For example, generate a manufactured exact vector for each RHS by applying the actual assembled operator, then independently record the intended vectors and any physical observables. Where the operator is poorly conditioned, a small true residual still does not imply a small forward error: require the manufactured solution discrepancy or an application-specific output gate separately. For a matrix-free operator, independently validate operator application on a small known state; using the same defective operator in both solve and residual check could conceal a discretization defect.

The release-tagged [Belos LinearProblem declaration](https://raw.githubusercontent.com/trilinos/Trilinos/trilinos-release-17-2-1/packages/belos/src/BelosLinearProblem.hpp) documents left and right preconditioner attachment and setup. In a staging C++ test with an already configured `problem`, use an explicit parameter list for the chosen PseudoBlock solver. The following proposed fragment assumes `ST` is real double, existing Tpetra multivector and operator types `MV` and `OP`, compatible maps and a correctly configured `RCP<Belos::LinearProblem<ST,MV,OP>> problem`. The caller supplies a valid operator A, vectors X and B, and all build and MPI initialization. The actual code was not compiled in this environment.

```cpp
auto params = Teuchos::rcp(new Teuchos::ParameterList);
params->set("Block Size", 2);
params->set("Deflation Quorum", -1);
params->set("Convergence Tolerance", 1.0e-9);
params->set("Implicit Residual Scaling",
            std::string("Norm of Preconditioned Initial Residual"));
params->set("Explicit Residual Scaling", std::string("Norm of RHS"));
if (!problem->setProblem())
    throw std::runtime_error("LinearProblem setup refused");
Belos::PseudoBlockGmresSolMgr<ST,MV,OP> solver(problem, params);
auto reason = solver.solve();
const bool loss = solver.isLOADetected();
const auto iterations = solver.getNumIters();
const auto reported = solver.achievedTol();
```

Record these outputs immediately after the solve, before another invocation resets diagnostics. The documented loss-of-accuracy flag pertains to the last solve and solver configuration; it is not a universal proof of absence of numerical error. Also inspect every original residual using the [release-tagged Tpetra MultiVector declaration](https://raw.githubusercontent.com/trilinos/Trilinos/trilinos-release-17-2-1/packages/tpetra/core/src/Tpetra_MultiVector_decl.hpp), here with the same unpreconditioned A:

```cpp
MV R(B->getMap(), B->getNumVectors());
A->apply(*X, R);
R.update(1.0, *B, -1.0);  // R = B - A*X
Teuchos::Array<typename MV::mag_type> rn(B->getNumVectors());
Teuchos::Array<typename MV::mag_type> bn(B->getNumVectors());
R.norm2(rn());
B->norm2(bn());
```

The staging harness must check finite values, map compatibility, the complete expected global RHS roster, return status, and all rn entries against declared absolute/relative thresholds (zero RHS included), as well as solution agreement for the manufactured case. The parameter setting of 1e-9 is a proposed solver setting for an isolated test, not a universal requirement. If the zero RHS is unsupported by the selected algorithm/scaling pathway, test it separately using a documented compatible configuration; the explicit acceptance gate still must retain and validate its output. Confirm which actual per-RHS residuals are reduced and that no post-solve transformation modified columns before validation. The norm evaluation entails global operations; do not report overhead-free validation.

## Compare valid multi-RHS workload rather than nominal batch size

Use a matrix including varying RHS scales and difficulty levels and repeat from identical starts for each candidate. Compare a one-RHS baseline with approved block sizes, then a warm-start workflow separately. Keep the matrix ordering and preconditioner compatibility unchanged except in explicit preconditioner experiments. For each job record preconditioner setup time, accumulated solve time, explicit residual-validation time, maximum memory, and rank/thread placement. Measure total accepted-work time, including re-solving rejected columns and any operator or preconditioner rebuilds. For a fixed operator reused over many vectors, report the actual amortization schedule; a setup cost charged once to one candidate and every job to another is not a fair comparison.

If any vector fails, retain its binary data and diagnostic history. Investigate map ownership, assembly, the effective preconditioner and the scaling convention before changing tolerance. Test a small model with independently known solution, preserve a cold reference, and consider a different preconditioner or a more robust solver if the prior method fails. Increasing relative tolerance or reducing the required quorum simply to obtain lower wall time changes the scientific work contract. Restore the approved prior setup and rerun the full acceptance policy upon rollback. Report only the runtime of actually tested target configurations and never substitute the mathematical oracle for an MPI or accelerator benchmark.

## Related reading

- [Trilinos Tpetra halo import/export qualification](/writing/trilinos-tpetra-halo-import-export-qualification/) — validate distributed vector ownership and transfer before trusting the operator.
- [PETSc KSP preconditioner scaling](/writing/petsc-ksp-preconditioner-convergence-scaling/) — related linear-solver decision framework with different API and convergence behavior.
- [PETSc Neumann null-space compatibility](/writing/petsc-neumann-nullspace-compatibility-qualification/) — separate consistency constraints when the physical operator is singular.
