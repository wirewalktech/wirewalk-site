---
layout: post
title: "PETSc TS: qualify terminal time before comparing transient solver cost"
seo_title: "PETSc TS Exact Final Time: Step Over, Interpolate or Match Step"
description: "Qualify terminal-time policy, returned and internal states, interpolation accuracy and valid transient work in PETSc 3.26.3."
summary: "A rational-arithmetic control separates step-over, interpolated and shortened final-step results, and exposes an equal-time but wrong-observable comparison."
date: "2027-01-02T05:38:44-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/petsc-ts-terminal-time-policy-qualification/
tags: [PETSc, ODE, Time Stepping, MPI, Numerical Methods, Benchmarking]
content_type: How-to
domain: HPC application performance
application: PETSc
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

A simulation intending to finish at physical time T may take a numerical step beyond T, interpolate a solution back to T, or alter the final time step to land on T. Two configurations nominally advancing to the same specified endpoint can therefore produce different state vectors, different work counts and different physical intervals. A transient benchmark that compares the final state using only an input end-time field can treat a longer integration or an interpolated state as identical to a step accepted at the specified time. This is especially subtle when using adaptive integration, where the distance from the last full step to the requested endpoint can differ across otherwise reasonable candidates.

The [PETSc 3.26.3 TSSetExactFinalTime documentation](https://petsc.org/release/manualpages/TS/TSSetExactFinalTime/) identifies three policy options: step over, interpolate, or match step. The [TSSolve interface](https://petsc.org/release/manualpages/TS/TSSolve/) explicitly warns that the internally held state and its time can differ from the solution returned by the solve because the method has stepped beyond the endpoint. That distinction gives an acceptance team something concrete to measure. This runbook is limited to a smooth initial-value problem with one prescribed endpoint, no events, no discontinuities and no coupled outer physics. The local fixture uses rational arithmetic and an explicit toy method; PETSc itself was not run.

## Freeze the endpoint and reporting contract

Declare an initial time, final requested time, state definition, units, output roster and error limits. Write down whether the downstream consumer requires an actual accepted integration step at the endpoint or will accept a sufficiently accurate interpolated solution at that time. Those are distinct result requirements, not preferences about the appearance of an output file. A campaign producing a snapshot for visualization may accept validated interpolation; a chained multiphysics solve may require a solver state and all relevant history at its handoff boundary.

Set the exact final time policy explicitly. The documented option names are `stepover`, `interpolate` and `matchstep` for `-ts_exact_final_time`. In the first case the final time may exceed the requested value; in the second the output solution is interpolated to the desired time if the integration overshoots; in the third the solver adapts the last step to match the requested endpoint. These are descriptions of the chosen PETSc API, not claims that every method provides the same interpolation order or support. Confirm the selected TS method's implementation and options on the installed release.

Remember that equality of output time is not a numerical accuracy test. A dense output formula can have an error budget different from the step integrator. A shortened step may affect stiffness, nonlinear convergence, linear-solver setup or the behavior of a method with multistep history. Compare integral observables or event-related state only if their definition agrees with the method and sampled interval. In particular this smooth test cannot qualify terminal events, algebraic constraints or solution jumps.

## Execute a known-answer endpoint control

Consider the differential equation y'=2t with y(0)=0, whose exact solution is y=t². Choose a fixed nominal step of 0.4 and target time 1. A midpoint increment integrates this linear derivative exactly, in rational arithmetic. A linearly interpolated state between two exact intermediate values is nevertheless not exact at the midpoint of a curved solution. This control intentionally models linear interpolation rather than PETSc's particular method-dependent interpolator.

Save the following as `petsc_finaltime_fixture.py`. It uses only the Python standard library and no actual TS solver.

```python
from fractions import Fraction as Q
# Exact toy y'=2t integrated by midpoint on rational times.
dt, target = Q(2, 5), Q(1)
def solve(policy):
    t, y, steps = Q(0), Q(0), []
    while t < target:
        old_t, old_y = t, y
        h = min(dt, target - t) if policy == "matchstep" else dt
        y += 2 * (t + h / 2) * h
        t += h
        steps.append(h)
    if policy == "interpolate":
        returned = old_y + (y - old_y) * (target - old_t) / (t - old_t)
        return t, target, returned, steps
    return t, t, y, steps

expected = {
    "stepover": (Q(6,5), Q(6,5), Q(36,25)),
    "interpolate": (Q(6,5), Q(1), Q(26,25)),
    "matchstep": (Q(1), Q(1), Q(1)),
}
for policy, answer in expected.items():
    internal, returned, y, steps = solve(policy)
    assert (internal, returned, y) == answer
    print(f"{policy}: step_end={float(internal):.2f}, "
          f"reported_t={float(returned):.2f}, y={float(y):.2f}, "
          f"steps={[str(x) for x in steps]}")
assert solve("stepover")[2] == solve("stepover")[1] ** 2
assert solve("interpolate")[2] != target ** 2
assert solve("matchstep")[2] == target ** 2
print("Endpoint and observable are independent admission gates: PASS")
```

```console
$ python petsc_finaltime_fixture.py
stepover: step_end=1.20, reported_t=1.20, y=1.44, steps=['2/5', '2/5', '2/5']
interpolate: step_end=1.20, reported_t=1.00, y=1.04, steps=['2/5', '2/5', '2/5']
matchstep: step_end=1.00, reported_t=1.00, y=1.00, steps=['2/5', '2/5', '1/5']
Endpoint and observable are independent admission gates: PASS
```

The step-over result is exactly correct at time 1.2, but it cannot be admitted as a result at time 1.0. The linear interpolation control yields the requested time, yet its value is 1.04 instead of 1. In the shortened-step case, the final step is 0.2 and this particular toy integrator gives the exact endpoint result. The program verifies independent time and state conditions. In this exercise all policies took three steps; neither the count nor the output vector length detects the defect. The arithmetic is exact rational arithmetic; the printed decimal strings are merely presentation.

For a real solver, replace this example with a smooth manufactured solution appropriate to the chosen spatial discretization and integration class. Pick a target time not divisible by the nominal fixed step. Compare the returned solution to the known solution at its actual reported time and, separately, at the required deadline. Include a case with a target that coincides with an unmodified step to ensure a negative control is not simply rejecting all configurations. A second refinement series should show the expected error trend for the specific integrator and its dense output, not the toy midpoint rule.

## Native staging procedure for PETSc

Perform this test within an isolated, small MPI allocation using the installed application executable that actually configures TS. Retain its prior runtime options file and initial condition generator. PETSc's [TSSetTimeStep](https://petsc.org/release/manualpages/TS/TSSetTimeStep/) sets a requested initial time-step size, which need not be the actual step used, depending on the solver and options. Fix the starting time, physical horizon, state, discretization and tolerances. In the non-adaptive control only, confirm that the selected method supports disabling its adaptation using the installed PETSc options database rather than assuming the specified step is always honored.

The native application should expose a result vector, not just a log line. A minimal instrumentation fragment, inserted into a small existing PETSc TS test after problem, solution and initial time have been configured, is:

```c
PetscReal returnedTime, internalTime;
PetscInt steps;
TSConvergedReason reason;

PetscCall(TSSetTimeStep(ts, 0.4));
PetscCall(TSSetMaxTime(ts, 1.0));
PetscCall(TSSetExactFinalTime(ts, TS_EXACTFINALTIME_MATCHSTEP));
PetscCall(TSSetFromOptions(ts)); /* record actual effective options */
PetscCall(TSSolve(ts, u));
PetscCall(TSGetSolveTime(ts, &returnedTime));
PetscCall(TSGetTime(ts, &internalTime));
PetscCall(TSGetStepNumber(ts, &steps));
PetscCall(TSGetConvergedReason(ts, &reason));
```

This is a proposed C fragment, not a compiled executable. The owning application supplies its TS context and non-null vector, initial time, solution initialization, method configuration and reporting routine. The [TSGetSolveTime reference](https://petsc.org/release/manualpages/TS/TSGetSolveTime/) defines its use only after a completed TSSolve call. Log both times, TS reason, accepted step roster, rejected-step count if available, numerical norm/error, and the application-specific work counters. Inspect the actual returned vector associated with the solve, not just the state returned by TSGetSolution. In particular do not assume data attached to the context have been rewound after interpolation. The TSSolve documentation describes this distinction directly.

Run three separately initialized invocations of the same local test with the distinct documented `-ts_exact_final_time` choices and capture effective options. If using a wrapper, validate that it passes the flag and does not silently overwrite it after TSSetFromOptions. A run ending because of a step limit, error, application termination or a different stop criterion cannot pass merely because the reported scalar looks plausible. Observe adaptive candidate steps and their rejection, repeated residual or Jacobian construction, linear iterations, and actual duration; final time policy is only one source of workload variation. Never override physical convergence or reduce checks to make a performance plot smoother.

## Compare valid completed workload and handoff resources

For a strong-scaling experiment keep the problem, time origin, target, endpoint policy and accuracy contract fixed. Then compare wall time, accepted physical interval, accepted steps and nonlinear/linear work. If some configurations choose a different adaptive sequence, report that variation rather than silently dividing by step count and calling the result equal. If one method runs extra overshooting work before interpolation, include it in time-to-returned-solution and allocated rank-seconds; the shorter logical duration does not erase the executed work. A cost table can expose whether an apparent speedup comes from fewer accepted seconds, fewer solver iterations within the same interval, or faster execution of equivalent work.

If the next job consumes a checkpoint, test continuation in a separate staging process with the same endpoint contract and complete method-dependent restart state. Comparing the solution vector alone cannot prove restoration of a multistep scheme, step adaptation history, application state or event bookkeeping. Record the input and output hashes and distinct internal and exported state times, and check continuity across the exact boundary. Fail the restart qualification rather than substitute a nearby state under the requested timestamp.

Use this gate alongside [PETSc nonlinear branch and Jacobian acceptance](/writing/petsc-snes-nonlinear-branch-jacobian-acceptance/) and [PETSc KSP convergence and scaling](/writing/petsc-ksp-preconditioner-convergence-scaling/). If the native comparison fails, preserve the logs and candidate output in their separate directories, return to the last qualified option set and rerun the baseline with the same starting state. A new scheduler placement or GPU configuration is eligible for throughput comparison only after the endpoint and correctness conditions hold; the local demonstration contains no target hardware or PETSc measurements.
