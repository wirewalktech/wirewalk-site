---
layout: post
title: "Qualify Spack lockfiles and binary caches across HPC node generations"
seo_title: "Spack HPC Environments: Lockfiles, CPU Targets and Build Caches"
description: "A repeatable Spack 0.23.1 qualification procedure for heterogeneous CPU generations, trusted binary caches, compiler/MPI compatibility and rollback."
summary: "Treat the locked dependency graph, concrete machine target and external runtime compatibility as separate acceptance gates for research software."
date: "2026-12-26T12:03:00-05:00"
category: Scientific Computing
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/spack-lockfiles-cpu-target-buildcache-qualification/
tags: [Spack, Compilers, HPC, Software Reproducibility, MPI]
content_type: Technical guide
domain: Scientific software
---

A reproducible software environment can still fail on half a heterogeneous cluster. Spack's lockfile freezes concrete package specifications, but the resulting executables and their external dependencies must remain compatible with the actual processor, operating system and runtime libraries on the node that executes them. The relevant release artifact is not just `spack.yaml` or a copied modulefile; it is a qualified combination of environment graph, package provenance, machine constraints and launch tests.

This guide uses the [Spack 0.23.1 environments](https://spack.readthedocs.io/en/v0.23.1/environments.html) and [build-cache documentation](https://spack.readthedocs.io/en/v0.23.1/binary_caches.html). Newer releases can change concretization and cache workflows; do not assume commands and package hashes are portable across releases. No Spack build was executed here.

## 1. Establish the fleet compatibility matrix

Inventory a representative node of each supported generation from an allocated job, not only from the login host. Record CPU model, instruction capabilities, operating-system release, glibc, compilers, network driver and MPI/runtime stack. For a mixed CPU fleet determine whether one conservative target suffices or whether a tuned environment per node class is justified. Do not assume that two x86-64 machines implement every identical SIMD extension.

```bash
lscpu
cat /etc/os-release
getconf GNU_LIBC_VERSION
spack --version
spack compiler list
spack config get packages
```

Collect only approved information and redact local paths or node names in any public report. Save the Spack commit, package repository/configuration revision, `spack.yaml`, `spack.lock`, compiler settings and external-package metadata. A lockfile captures concrete specs but isn't itself a copy of every source archive, package recipe, compiler binary or external library.

## 2. Concretize in an isolated build environment

As a minimal proposal, a staging manifest might request a deliberately conservative CPU target:

```yaml
spack:
  specs:
  - hdf5 +mpi target=x86_64
  concretizer:
    unify: true
```

This is a specification of intent for illustration, not a recommendation to select that target for all applications. Validate the supported targets against the actual installed release and choose the compiler/MPI provider approved by the site. A production manifest must pin meaningful versions and variants, including external MPI and accelerator dependencies where applicable.

Use a private staging installation and environment (with write access only to a test store and cache). Review a copy of the manifest before concretization:

```bash
spack env create qualification spack.yaml
spack env activate qualification
spack concretize
spack find -cl
spack install
```

Installation can consume substantial disk and CPU time, so use a build allocation, allowed mirror and explicit resource budget. Review emitted dependency hashes and machine targets before publishing. The [Spack manifest and lockfile model](https://spack.readthedocs.io/en/v0.23.1/environments.html) preserves the resolved graph on a compatible machine when the environment is recreated from a lockfile. Recreating an environment from a manifest alone can resolve different versions, targets or dependencies.

A tuned environment for a new CPU generation should be a separate release, with an explicit scheduler placement contract or compatible module selection logic. Relabeling a tuned binary as generic does not make it safe on older CPUs.

## 3. Demonstrate cache-only recovery

The objective of this test is to distinguish a truly available, trusted binary artifact from an installation that silently rebuilt it. Prepare a clean, isolated consumer installation with no matching installed packages, using the approved signed staging mirror. Do not overwrite the shared software store or blindly trust fetched signing keys. Fingerprints and trust policy must be independently confirmed by the software owner.

Use the lockfile copied from the qualified release and review its store and external references:

```bash
spack env create recovered /path/to/qualified/spack.lock
spack env activate recovered
spack mirror list
spack buildcache list
spack install --use-buildcache only
spack find -cl
```

The 0.23.1 cache guide documents the cache-only install option. A missing artifact is a failed **cache coverage** gate; do not silently fall back to source builds and report successful binary restoration. Previously installed compatible dependencies can also mask a missing cache artifact, hence the clean consumer requirement. Where externals are configured, they remain external and must be checked separately.

## 4. Test runtime and rollback independently

Run the site's tiny scientific smoke workload under each declared node generation in separate test allocations. Test executable launch, shared-library resolution, a small MPI exchange on the approved transport, and a small parallel file read/write when relevant. Compare results with an accepted reference using an application-defined tolerance rather than assuming byte-identical floating-point behavior on every CPU generation. Then capture elapsed time and CPU affinity for a repeatable workload; a build that launches may still have poor performance on its fallback target.

Require these independent gates:

- The approved manifest and lock hashes match the release record.
- The intended concrete specs are present and recover from the signed cache.
- External compiler/runtime and MPI/provider, kernel/device prerequisites match the approved compatibility matrix.
- A smoke test succeeds on **each** advertised node family with numerical and performance evidence.
- The prior immutable software release remains selectable through the existing module or environment policy.

Publish only a reference to the new environment after staging, not an in-place destructive update. Roll back by choosing the previous qualified release; avoid uninstalling anything still in use. The lockfile is necessary for reproducing software selection, but the runtime acceptance evidence is what qualifies the software for scientific jobs.

**Sources:** [Spack 0.23.1 environments](https://spack.readthedocs.io/en/v0.23.1/environments.html), [binary caches](https://spack.readthedocs.io/en/v0.23.1/binary_caches.html), [basic usage](https://spack.readthedocs.io/en/v0.23.1/basic_usage.html).

[More in the HPC engineering field library](/guides/engineering-field-library/#scientific-workloads).

Related engineering method: [Prove x86 AMX permission and library dispatch inside the HPC allocation](/writing/linux-amx-xstate-permission-library-dispatch-acceptance/).
