---
layout: post
title: "Verify shared mount identity before HPC node service admission"
seo_title: "HPC Mount Admission: systemd RequiresMountsFor and findmnt"
description: "Prevent compute-node services from writing into a local fallback directory by checking mount dependencies, exact mountpoint identity, and application readiness."
summary: "A tiny native findmnt fixture distinguishes a visible directory covered by a parent filesystem from an actual expected shared mount; a proposed systemd contract is designed to make a missing mount visible as a start-job failure."
date: "2027-01-01T20:36:14-05:00"
category: HPC Operations
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-systemd-shared-mount-admission/
tags: [HPC, systemd, Linux, Storage, Provisioning, Compute Nodes, Reliability]
content_type: Technical guide
domain: HPC host provisioning
reference_topics: [provisioning, os-kernel, storage, reliability, observability]
---

A compute image can contain the directory where a shared project filesystem should appear, yet that directory might be backed only by the node-local root or scratch filesystem. If a service starts successfully in this state, it can stage input from the wrong generation or write output where the rest of the cluster cannot see it. Automatic job cleanup or a later node reimage may silently remove the only copy of the data.

An HPC admission policy should test the required mount dependency, the actual mountpoint and the identity of the mounted resource in the workload's visibility context. Checking that a directory exists is necessary in some workflows, but it does not verify any of those properties. A healthy scheduler daemon or successful configuration rollout also does not certify that a particular execution environment can access the intended storage.

The documentation baseline is [systemd 257.13 unit configuration](https://manpages.debian.org/trixie/systemd/systemd.unit.5.en.html), [service configuration](https://manpages.debian.org/trixie/systemd/systemd.service.5.en.html) and [util-linux 2.41.5 findmnt(8)](https://manpages.debian.org/trixie/util-linux/findmnt.8.en.html). The small findmnt probe was run locally and requires no mounting privileges. No systemd service activation, network filesystem, storage failover, scheduler or production node was tested.

## Distinguish dependency, exact mountpoint and source identity

systemd's RequiresMountsFor directive adds requirement and ordering dependencies for mount units that are needed to access the specified absolute path. That is useful for sequencing a service after known mount units, even for mounts otherwise marked noauto in the supported configuration. It does not define the intended mount itself. If no dedicated mount unit has been provisioned for a path, the dependency graph may be satisfied by the existing covering filesystem.

Use an exact mountpoint check where the architecture requires a specific mount. The findmnt --target option identifies the filesystem containing a path and may walk up the tree to the covering mount. The --mountpoint option is intended to match the specified mountpoint itself. A visible directory, a covering mount and an exact mount have different meanings. Even a successful exact query is not sufficient on its own: a different mount may be attached at that path.

| Evidence | What it can establish | What is still missing |
| --- | --- | --- |
| Directory exists | The visible path is present. | Whether storage is mounted there, whether it is the intended source. |
| findmnt --target output | The path is covered by the reported filesystem in the observer's namespace. | Whether that filesystem starts at the specific required mountpoint. |
| findmnt --mountpoint output | An exact mountpoint exists in the observation context. | Correct origin, filesystem type, accessibility and application path scope. |
| Expected source, type and content identity checked | The specific observed mount matches the declared storage contract and known generation. | Ongoing availability, workload correctness and recovery under disruption. |

The expected mountpoint might be the ancestor of an application directory, such as a project filesystem supporting thousands of subdirectories. Assert the actual mountpoint from the design rather than demanding that every subdirectory be a mountpoint. For bind mounts, multiple mount roots, or namespace-specific compositions, validate the documented intended mapping instead of simply requiring one arbitrary filesystem source string. Capture observations from the actual service or job's mount namespace; a host administrator's view might differ from that of a container or service with restricted mount propagation.

## Demonstrate the local fallback condition safely

This Python fixture creates an ordinary temporary directory in the current authorized private workspace. It queries the covering filesystem and then queries the same path as an exact mountpoint. Because the directory is freshly created without setting a mount, only its covering filesystem should be found. An additional exact query of that parent mount is a positive control. Nothing is mounted, unmounted, or written to a remote filesystem.

Save as mount-gate.py and run from an approved workspace where the existing filesystem can create a small temporary directory. The script uses explicit JSON columns so it does not depend on the utility's default presentation. It distinguishes no-match return from malformed or failed output.

```python
import json, pathlib, subprocess, tempfile

def query(option, path):
    p = subprocess.run(["findmnt", "--json", "--output", "TARGET,FSTYPE",
                        option, str(path)], capture_output=True, text=True)
    if p.returncode == 1 and not p.stdout.strip() and not p.stderr.strip():
        return []
    p.check_returncode()
    return json.loads(p.stdout)["filesystems"]

with tempfile.TemporaryDirectory(prefix="mount-test-", dir=".") as work:
    path = pathlib.Path(work).resolve()
    covering = query("--target", path)
    assert len(covering) == 1
    target = pathlib.Path(covering[0]["target"])
    assert target != path and target in path.parents
    print("test path exists:", path.is_dir())
    print("covering filesystem type:", covering[0]["fstype"])
    print("covering mount is parent:", target in path.parents)
    exact = query("--mountpoint", path)
    print("test path is actual mountpoint:", bool(exact))
    assert not exact
    control = query("--mountpoint", target)
    assert len(control) == 1 and pathlib.Path(control[0]["target"]) == target
    print("covering mount exact-query control:", bool(control))
```

Actual local execution on January 1, 2027:

```console
$ python --version; findmnt --version; python mount-gate.py
Python 3.12.16
findmnt from util-linux 2.41.5
test path exists: True
covering filesystem type: ext4
covering mount is parent: True
test path is actual mountpoint: False
covering mount exact-query control: True
```

This demonstrates the exact-versus-covering distinction on a local filesystem. It does not imply that any actual HPC filesystem is absent or that an exact mount guarantees correct source content. On another host, layered mounts might produce multiple exact rows; do not silently choose the first one without an explicit policy. A missing query result or limited mount visibility is inconclusive for that application environment.

## Design a fail-visible staged service contract

For an illustrative service requiring the exact mountpoint /srv/research, the following is a proposed systemd drop-in fragment, not a deployed configuration. Substitute the site-approved mountpoint and an approved executable checker implemented by the infrastructure owner. Review the base unit and its existing dependencies first.

```ini
[Unit]
RequiresMountsFor=/srv/research
AssertPathIsMountPoint=/srv/research

[Service]
ExecStartPre=/usr/local/libexec/check-research-mount
```

This makes the missing mount a visible start-job failure instead of treating the ordinary path as good enough. systemd distinguishes assertions from conditions: an unmet assertion fails the start job but does not necessarily put the service unit itself into the failed state. An unmet ConditionPathIsMountPoint normally skips activation. A mandatory pre-start checker exits unsuccessfully on a mismatch so the service's ordinary ExecStart is not reached. Do not prefix this checker with a dash that suppresses shell-command failure semantics in unit execution.

The checker should compare the approved mount identity, type, namespace visibility and expected content marker; it should reject missing/ambiguous results or unreadable markers. In staging, an authorized positive query can be inspected using:

```bash
: "${REQUIRED_MOUNT:?Set the approved exact mountpoint}"
findmnt --json --mountpoint "$REQUIRED_MOUNT" --output TARGET,SOURCE,FSTYPE
```

For automated checks, parse the JSON and compare the exact returned target and expected type/source representation with the approved configuration rather than grep a substring. A filesystem provider may represent export aliases, UUIDs, bind roots and multiple sources differently; use a provider-specific identity contract. The marker is an immutable, owner-approved test generation or a read-only known-answer file whose expected identity is recorded outside the mount. Do not create that marker on an unverified mount just to make the check pass.

When using service or execution namespaces, ensure the check happens in a context equivalent to the actual workload; a pre-start process's mount view is not automatically proof for all later subprocesses or containers. Repeat in the job's actual namespace. Path checking is also a time-of-check observation, not a guarantee against subsequent storage interruption. Do not disable safety mechanisms simply to make a pre-start probe succeed.

## Rehearse node admission and fallback

Use dedicated staging nodes or an isolated disposable VM with a supported test mount. Start with a healthy reference; verify mount identity and known data before running the expensive job. Include a planned no-mount case using a fresh local directory and a wrong-source case using a different approved synthetic dataset where permitted. Confirm that both block the intended workflow. Never disconnect a live filesystem, create a conflicting mount on a production node, or invoke an actual shared service restart merely to test the gate.

Monitor the actual systemd job result, the checker exit status and journal, and the scheduler admission state. An assertion failure's unit status must not be confused with a normal active service result. A storage service can establish its own readiness only after the actual read/write workflow is supported; a mount may be present yet unresponsive. Probe the declared safe operation with a bounded service-specific deadline under the approved failure policy. Timeouts require investigation rather than broad retries that could overwhelm the storage system.

Accept the node only when the correct mount identity is visible to the real workload and the approved reference operation succeeds. A later shared-storage failure requires a separately designed workload recovery or scheduler drain contract; startup dependencies alone cannot solve it. If staging tests fail, withdraw the candidate node image or service configuration, restore only the prior approved drop-in and mount definitions through the infrastructure owner's change process, and repeat the healthy reference. Preserve any local fallback data first; never delete a directory based solely on the assumption that it should have been a mount.

Primary references: [systemd 257.13 unit](https://manpages.debian.org/trixie/systemd/systemd.unit.5.en.html), [systemd service](https://manpages.debian.org/trixie/systemd/systemd.service.5.en.html), and [util-linux 2.41.5 findmnt](https://manpages.debian.org/trixie/util-linux/findmnt.8.en.html), reviewed January 1, 2027.

Read next: [Slurm elastic-node readiness](/writing/slurm-elastic-node-resume-readiness-acceptance/), [storage remote client mount qualification](/writing/gpfs-client-cluster-remote-mount/), [node-local scratch staging](/writing/slurm-node-local-scratch-staging-result-publication/).
