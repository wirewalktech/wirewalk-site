---
layout: post
title: "Ansys Mechanical modal analysis: qualify PCG Lanczos against Block Lanczos"
seo_title: "Ansys Mechanical Modal PCG Lanczos vs Block Lanczos"
description: "Test Mechanical APDL 2025 R2 modal eigensolver selection with frequency matching, mode-shape correlation, memory and elapsed-time gates."
summary: "Compare two documented extraction methods for the lowest structural modes while holding mesh and output fixed and checking mode equivalence before accepting speed."
date: "2027-01-01T09:20:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ansys-mechanical-modal-lanczos-solver-validation/
tags: [HPC, Ansys Mechanical, APDL, Modal Analysis, Eigenvalue, CPU, Performance]
content_type: How-to
domain: HPC application performance
application: Ansys Mechanical
app_family: commercial-simulation
---

Modal extraction often appears early in an engineering workflow and may feed response spectrum, harmonic or transient calculations. A modal benchmark that simply reports the lowest twenty frequencies and a faster runtime can hide a missing mode family, different expanded shapes or inaccurate mode participation. The hardware decision should use the accepted modal basis, not a solver name or raw elapsed seconds.

Mechanical APDL 2025 R2 supports multiple mode extraction methods through `MODOPT`. The vendor describes Block Lanczos using sparse direct linear solution, while PCG Lanczos uses an iterative preconditioned conjugate-gradient approach. Documentation identifies PCG Lanczos as a candidate for relatively few low-frequency modes of large, well-conditioned models, particularly three-dimensional solid structures. It is not a universal replacement for Block Lanczos. This comparison is a source-verified runbook for staging use, not an executed Ansys benchmark.

## Check the model and extraction requirements

Choose an undamped structural modal case with symmetric matrices, physically appropriate constraints and a documented requirement for the lowest twenty modes. Avoid unsupported formulations. In 2025 R2 the PCG Lanczos applicability guidance includes restrictions related to superelements, certain Lagrange-multiplier contact formulations and mixed displacement-pressure elements. Read the method-specific restrictions for the precise element and connection settings; do not alter the finite element formulation just to make the benchmark method eligible.

Use a licensed APDL 2025 R2 installation and an approved staging allocation. If using Workbench Mechanical, confirm the realized MAPDL commands in the generated input and extraction method in solver output. Preserve the model and mesh, material and mass settings, constraints, prestress status if applicable, mode normalization, expanded modes and result file policy. For each candidate keep the same CPU cores, placement, memory quota and scratch path. If the model has rigid-body modes, document their expected number and required handling; do not drop near-zero modes from the results merely to simplify correlation.

## Set up the A/B extraction

The 2025 R2 `MODOPT` command reference lists method labels LANB for Block Lanczos and LANPCG for PCG Lanczos. For an eligible modal analysis with twenty requested modes beginning near zero frequency, the alternative command lines are:

```text
MODOPT,LANB,20,0
```

```text
MODOPT,LANPCG,20,0
```

These are alternatives inside otherwise complete, separate APDL modal input copies in the solution processor. They are not a standalone APDL model. Use only the one line appropriate to each candidate, retain the actual frequency range and all required output/expansion settings, and confirm solver logs state the intended extraction method. An explicit upper frequency bound or other command arguments should be preserved consistently if required by the accepted study. A high-frequency extraction or a search over many modes may not suit PCG Lanczos.

| Trial | Extraction method | Held constant |
| --- | --- | --- |
| D | Block Lanczos | Model, requested modes, range, normalization, expansion and resources |
| I | PCG Lanczos | Same as D |

Run at least three repetitions if the reservation permits, alternating order and using fresh working directories. Collect the full solver output, actual extracted and expanded modal counts, eigenfrequencies, elapsed time by phase where available, peak job memory, scratch usage and warnings. Distinguish eigensolution from result expansion and writing; the latter may dominate a study that stores every expanded mode over a very large mesh.

## Verify an equivalent modal basis

Frequency order alone is unreliable for nearly repeated modes. Compare frequencies at a predefined relative tolerance, with absolute tolerance near zero, and mode-shape correlation on the same degrees of freedom. A sign change in a real eigenvector is physically immaterial. For real mode vectors `u` and `v` on identical sampled degrees of freedom, the modal assurance criterion (MAC) provides a normalized correlation:

`MAC(u,v) = abs(dot(u,v))^2 / (dot(u,u)*dot(v,v))`

This unweighted form is an illustrative validation metric, not an Ansys solver convergence guarantee. Use an appropriate mass weighting or approved correlation procedure if the downstream engineering analysis requires it. Choose the tolerance with the responsible engineer. Confirm vectors use the same coordinates and consistent DOF selections and exclude neither unexplained differences nor missing modes. For exactly or nearly repeated eigenvalues, eigenvectors may rotate within the eigenspace: compare the span of the matched group and its aggregate participation instead of insisting on one-to-one high MAC.

Check reported extraction warnings, numerical residual information where available, orthogonality and expected rigid-body modes. If the modal basis supports a downstream load case, check directional effective mass or participation and perform the intended response-validation step. The lowest twenty frequencies alone may not provide adequate participation in the required frequency range.

## Choose the deployment route

Compare wall time, peak memory and scratch per accepted modal basis. A good PCG result may permit a lower-memory node allocation, but a convergence failure or substantial accuracy difference makes the proposed method inappropriate regardless of nominal speed. For poorly conditioned models, difficult element formulations or larger mode counts, retaining Block Lanczos may be the more defensible capacity plan.

For rollback, restore the original APDL input and modal extractor, preserve the trial artifacts and rerun the established modal checks. Do not repurpose a candidate eigenbasis in a downstream production calculation until it passes the predefined acceptance criteria.

## References and related guidance

- [Mechanical APDL 2025 R2 MODOPT command](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/ans_cmd/Hlp_C_MODOPT.html)
- [Mechanical APDL 2025 R2 Structural Analysis Guide: comparing mode extraction methods](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/ans_str/Hlp_G_STR3_15.html)
- [Ansys 2025 R2 theory reference: eigenvalue and eigenvector extraction](https://ansyshelp.ansys.com/public/views/secured/corp/v252/en/ans_thry/thy_tool13.html)
- [Ansys Mechanical direct sparse memory and scratch sizing](/writing/ansys-mechanical-sparse-solver-memory/)
- [Test HPC solver NUMA and first-touch placement](/writing/test-hpc-solver-numa-first-touch-memory-placement/)

**Related acceptance guide:** [An open sparse eigenproblem known-answer and eigenspace check](/writing/scipy-eigsh-shift-invert-eigenspace-acceptance/).
