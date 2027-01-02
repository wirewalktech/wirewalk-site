---
layout: post
title: "Qualify CUDA binaries across Hopper and Blackwell before pool expansion"
seo_title: "CUDA Fatbin Portability: Hopper, Blackwell and PTX JIT Acceptance"
description: "Inspect CUDA device code, force PTX JIT in an isolated run, and qualify native cubins and correctness across mixed GPU generations before admitting jobs."
summary: "Treat a GPU architecture migration as a binary and dependency qualification, not a successful container pull."
date: "2027-01-01T07:55:00-05:00"
category: GPU Infrastructure
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/cuda-fatbin-generation-admission-test/
tags: [CUDA, NVIDIA, GPU, Blackwell, Hopper, Portability, Acceptance]
content_type: Technical guide
domain: GPU and accelerator systems
---

A successful container import on a new GPU node is not proof that the container's kernels can run. The host executable might start, initialize CUDA and even finish preprocessing before its first accelerated operation fails. When a site adds Blackwell to a Hopper estate, it needs a release contract for device binaries in executable files, dynamically loaded libraries, generated kernels and optional fast paths. A driver revision check cannot establish all four.

The [CUDA 12.8.1 Blackwell compatibility guide](https://docs.nvidia.com/cuda/archive/12.8.1/blackwell-compatibility-guide/index.html) distinguishes native GPU machine code (cubins) from PTX code compiled at runtime by the driver. Cubin compatibility does not cross major compute capabilities. Conventional PTX is a path forward to a compatible later device, subject to driver JIT support; architecture-specific conditional features such as `compute_90a` are not generic forward-compatible PTX. This procedure targets Linux with an approved CUDA 12.8.x build environment and compatible driver. The command sequence is documented, not a recorded GPU execution.

## 1. Identify what will actually execute

Build a release record per supported application or container digest. Capture the exact image contents, CUDA runtime and toolkit if present, driver, GPU model, compute capability, loaded library versions and dynamically compiled operators. Separate host driver components from the runtime shipped within the container. Use the organization's supported driver/toolkit pairing from [NVIDIA's compatibility documentation](https://docs.nvidia.com/deploy/cuda-compatibility/).

On a disposable allocated node, inventory the physical GPU identity. CUDA device enumeration inside a restricted job may differ from the host's numbering.

```bash
nvidia-smi --query-gpu=uuid,name,pci.bus_id,driver_version --format=csv
nvcc --version
cuobjdump --version
```

If the deployment image lacks development tools, analyze an exact copy offline using the approved matching toolkit. The [CUDA 12.8.2 Binary Utilities reference](https://docs.nvidia.com/cuda/archive/12.8.2/cuda-binary-utilities/index.html) describes two useful listings. Here, replace the path with a verified owned artifact, not an arbitrary system file.

```bash
cuobjdump --list-elf ./solver
cuobjdump --list-ptx ./solver
cuobjdump --list-elf ./libcustomops.so
cuobjdump --list-ptx ./libcustomops.so
```

Retain the raw lists. Missing PTX in a given library is acceptable only where its supported native targets cover the intended deployment matrix. A lack of device code in a host-only executable can be expected. The artifact inventory must include the library that actually launches kernels, not just a wrapper executable.

## 2. Stage native and forced-PTX paths separately

For owned CUDA source and a CUDA 12.8 toolchain, an illustrative build contract for Hopper and datacenter Blackwell targets is below. The architecture choices are deliberately limited to `sm_90` and `sm_100`; use the exact compute capability of the devices in the purchase specification. Do not treat this as suitable for all Blackwell products.

```bash
nvcc -O2 \
  -gencode=arch=compute_90,code=sm_90 \
  -gencode=arch=compute_100,code=sm_100 \
  -gencode=arch=compute_90,code=compute_90 \
  -o solver solver.cu
```

This is a build template for the site's own source, not a downloadable solver. Production code must carry its ordinary link libraries, optimization and scientific validation flags. Third-party packages require their supported binary distribution or build procedure.

Run the same small deterministic validation input in a fresh process on each GPU architecture. Then repeat with the forced-PTX mode. The latter deliberately ignores embedded cubins and can reveal missing PTX or unsupported JIT paths; it is a diagnostic, not a performance configuration.

```bash
env -u CUDA_FORCE_PTX_JIT ./solver validation-input
env CUDA_FORCE_PTX_JIT=1 ./solver validation-input
```

These are placeholders for a solver's real validation interface. Set an execution timeout appropriate to compilation and workload duration. Keep the forced mode scoped to its child process. If ordinary mode succeeds while forced PTX fails, record whether the deployment policy permits native-only binaries for precisely those supported targets. Failure of forced PTX alone does not establish that an existing native Blackwell binary is unsupported.

## 3. Test more than the first kernel

Use the actual dynamic operators, CUDA graph or compilation paths, distributed communication path, precision modes and checkpoint reloads expected in production. Compare against a reference produced by the existing qualified software: finite results, correct shape, agreed numerical tolerances and correct termination. Verify an unsupported-target negative control rejects clearly before producing accepted data. Measure cold-process initialization and warmed throughput separately; cache behavior may make a second start unrepresentative of an empty cache. If evaluating JIT without an existing cache, use an isolated temporary directory and restore the normal environment afterward.

Require each supported device class to pass ordinary execution and the site's explicit portability policy. Document any conditional-feature path as a separate architecture-specific release. Never mask a launch failure by silently redirecting the workload to CPU. Rollback means retaining the prior image and scheduler admission mapping, not modifying a working driver to accommodate an unqualified image.

This complements [driver and kernel release units](/writing/nvidia-driver-kernel-upgrade-release-unit/) and [scientific correctness with CUDA debugging](/writing/cuda-gdb-compute-sanitizer-correctness/). The binary acceptance gate converts a vague "CUDA-compatible" claim into a device- and artifact-specific decision.

Related engineering method: [Qualify CUDA cooperative grid residency before fusing device-wide phases](/writing/cuda-cooperative-grid-residency-admission/).
