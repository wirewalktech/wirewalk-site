---
layout: post
title: "Qualify an offline Python wheelhouse before releasing AI cluster images"
seo_title: "Offline Python Wheelhouse Acceptance: pip Hashes, ABI and HPC Runtime"
description: "Prove Python dependency closure with hash-locked offline wheels, reject changed artifacts and qualify native GPU and MPI runtime compatibility."
summary: "A clean consumer install, a deliberately incomplete dependency set and a modified-wheel test reveal whether a Python software mirror can reproduce a compute-node environment."
date: "2027-01-01T15:28:37-05:00"
category: AI Infrastructure
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/pip-offline-wheelhouse-closure-acceptance/
tags: [AI Infrastructure, HPC, Python, pip, Software Environment, Reproducibility, Provisioning]
content_type: Technical guide
domain: HPC and AI software provisioning
reference_topics: [software-environments, provisioning, reliability, benchmarking]
---

A login-node Python install can work because the environment already contains native libraries and packages that are absent from an empty compute-node environment. A new image might silently fetch dependencies from an external index during a rollout and look successful until a restricted node or future recovery installation loses that route. For AI training and scientific Python, software-release acceptance should require a clean, offline reconstruction from an approved set of artifacts followed by a separate hardware/runtime test.

This guide uses the [pip secure installation reference](https://pip.pypa.io/en/stable/topics/secure-installs/), [pip install CLI](https://pip.pypa.io/en/stable/cli/pip_install/), [pip download CLI](https://pip.pypa.io/en/stable/cli/pip_download/) and the [Python packaging compatibility-tag specification](https://packaging.python.org/en/latest/specifications/platform-compatibility-tags/). The pip documentation observed January 1, 2027 identified release 26.3.1; the actual local fixture below executed pip 26.3 with Python 3.12.16. The tested behavior is the offline hash and dependency closure mechanism, not compatibility with a particular CUDA, ROCm or MPI release.

## Separate the package graph from the cluster runtime

For each supported compute image record architecture, Python implementation and version, pip version, OS image digest and kernel, native ABI and libc, and accelerated runtime/driver requirements. Include compiler libraries, the site's accelerator and communications provider, and external library resolution where needed. Python wheel compatibility tags encode important interpreter and platform constraints, but they do not completely establish that device code, drivers or MPI linkage operate correctly.

Keep a fully resolved requirements set for the intended compatibility cohort, with approved exact versions and cryptographic hashes covering the wheels that may be selected. A hash is useful only when the expected hash was obtained and approved independently of the bytes subsequently checked. Hash verification is not proof that an artifact is free from vulnerabilities, that the package metadata is complete, or that it is appropriate for all node types.

Populate a staging wheelhouse from a controlled approved source in an isolated build allocation. For already prepared hashed requirements, an online preparation step may be:

```bash
python -m pip download --only-binary=:all: --require-hashes \
  --dest "$WHEELHOUSE" -r release-requirements.txt
```

This is a proposed command using an already reviewed lock file and site-approved package source, not a command executed for this article. Do not allow an uncontrolled extra index to change artifact selection. If source builds are needed, perform them as explicit separate qualified build tasks, inventory the exact binary outputs and their hashes, then admit them to the wheelhouse. A requirements file intended for a different architecture is not a reliable manifest for another cohort.

## Prove a fresh consumer can reconstruct the environment

In a disposable consumer VM or isolated job with no network egress, create a fresh virtual environment using the approved interpreter. Confirm the wheelhouse is read-only. Use a pinned, independently provisioned pip build and review both the configuration and lock for embedded remote links, direct references or extra sources. The following is a staging procedure:

```bash
python -m venv /scratch/ww-qualification-venv
source /scratch/ww-qualification-venv/bin/activate
python -m pip --version
PIP_CONFIG_FILE=/dev/null python -m pip --isolated --disable-pip-version-check install \
  --no-index --find-links "$WHEELHOUSE" --require-hashes \
  --only-binary=:all: --no-cache-dir -r release-requirements.txt
python -m pip check
python -m pip freeze --all
```

Set `WHEELHOUSE` before the test and replace the virtual environment path with a fresh private scratch location. Verify the desired pip version in the resulting virtual environment; its bundled bootstrap version may differ. Do not change a shared image, login-node environment or production package mirror. A network restriction is still necessary because `--no-index` by itself does not reject arbitrary remote URLs or file references in a requirements file. The offline command consumes only reviewed local artifacts.

Verify all required libraries are present, and that dependency resolution succeeded without relying on preinstalled site packages. The `pip check` command checks Python metadata consistency, not import behavior, dynamic linker consistency, accelerator support or package security. Preserve the lock, local wheel inventory, installation report and environment inventory as distinct acceptance artifacts.

## Run a local known-answer rejection test

This runnable fixture makes two tiny original pure-Python wheels in temporary storage, uses a complete lock for a successful install, then verifies that an omitted transitive hash and changed dependency wheel bytes are rejected. No remote package is fetched and no existing environment is changed.

```python
"""Build two tiny, original wheels in temporary storage and test pip hash closure."""
import base64
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

def wheel(root, name, requires=()):
    module = name.replace("-", "_")
    dist = module + "-1.0.dist-info"
    path = root / (module + "-1.0-py3-none-any.whl")
    metadata = "Metadata-Version: 2.1\nName: "+name+"\nVersion: 1.0\n"
    metadata += "".join("Requires-Dist: "+r+"\n" for r in requires)
    files = {module+"/__init__.py": b"VALUE = 7\n",
             dist+"/METADATA": metadata.encode(),
             dist+"/WHEEL": b"Wheel-Version: 1.0\nGenerator: wirewalk-fixture\nRoot-Is-Purelib: true\nTag: py3-none-any\n"}
    record = []
    for filename, content in files.items():
        h = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode().rstrip("=")
        record.append(f"{filename},sha256={h},{len(content)}")
    files[dist+"/RECORD"] = ("\n".join(record+[dist+"/RECORD,,"])+"\n").encode()
    with zipfile.ZipFile(path, "w") as archive:
        for filename, content in files.items():
            archive.writestr(filename, content)
    return path

with tempfile.TemporaryDirectory(prefix="wirewalk-wheel-") as td:
    root = Path(td)
    wheelhouse = root/"wheelhouse"
    wheelhouse.mkdir()
    dep = wheel(wheelhouse, "wwfixture-core")
    top = wheel(wheelhouse, "wwfixture-addon", ("wwfixture-core==1.0",))
    def lockline(name, path):
        return f"{name}==1.0 --hash=sha256:{hashlib.sha256(path.read_bytes()).hexdigest()}\n"
    good = root/"good.txt"
    good.write_text(lockline("wwfixture-addon", top) + lockline("wwfixture-core", dep))
    partial = root/"partial.txt"
    partial.write_text(lockline("wwfixture-addon", top))
    env = {k:v for k,v in os.environ.items() if not k.startswith("PIP_")}
    env["PIP_CONFIG_FILE"] = os.devnull
    def attempt(lock, target):
        return subprocess.run([sys.executable, "-m", "pip", "--isolated", "--disable-pip-version-check",
            "install", "--no-index", "--find-links", str(wheelhouse), "--require-hashes",
            "--only-binary=:all:", "--ignore-installed", "--no-cache-dir", "--target",
            str(root/target), "-r", str(lock)], env=env, capture_output=True, text=True)
    first = attempt(good, "accepted")
    assert first.returncode == 0, first.stderr
    assert (root/"accepted/wwfixture_core/__init__.py").is_file()
    assert (root/"accepted/wwfixture_addon/__init__.py").is_file()
    print("complete lock: accepted")
    second = attempt(partial, "partial")
    assert second.returncode != 0 and "hashes are required" in second.stderr.lower(), second.stderr
    print("missing dependency hash: rejected")
    with zipfile.ZipFile(dep, "a") as archive:
        archive.writestr("unapproved.txt", "changed bytes")
    third = attempt(good, "changed")
    assert third.returncode != 0 and "do not match the hashes" in third.stderr.lower(), third.stderr
    print("changed wheel bytes: rejected")
```

The actual local Python 3.12.16 / pip 26.3 run on January 1, 2027 reported:

```text
complete lock: accepted
missing dependency hash: rejected
changed wheel bytes: rejected
```

The first installation populated a separate temporary target directory. The two rejection tests each used another target and no network. The added bytes changed the wheel digest; the fixture tests checking the exact archived bytes, not the effect of executing an untrusted wheel. No third-party packages were installed, and the fixture does not measure installation throughput or claim a production image is accepted.

## Test compatibility and rollback beyond the packaging layer

After the complete clean install, schedule a short nonproduction test allocation on each declared node type. Confirm the interpreter and imported package paths, compare linked runtime versions with the cohort record, run a small known-answer scientific operation and, where relevant, execute an approved GPU kernel or multi-rank collective test. Verify device discovery and expected backend selection; CPU fallback can create valid numerical results while defeating the intended accelerator deployment. Match results and configured numerical tolerances across candidate and baseline. A passing import alone does not demonstrate this.

The release acceptance gate requires offline dependency closure, matching wheel hashes, metadata consistency, runtime function and placement on each advertised node cohort. Keep failed logs rather than silently adding a wheel during rollout. Publish releases into versioned paths rather than editing a shared environment in place, retain the previous qualified image and wheelhouse, and revert an isolated canary to its previous environment identity if any gate fails. Never repair a production package tree as a way to make a staging test pass. See [Spack lockfiles and cache-only recovery](/writing/spack-lockfiles-cpu-target-buildcache-qualification/) and [container MPI and RDMA compatibility](/writing/apptainer-mpi-rdma-host-container-compatibility/) for complementary package and runtime boundaries.
