---
layout: post
title: "Gate NVSwitch compute-node readiness on Fabric Manager and GPU registration"
seo_title: "NVIDIA Fabric Manager and NVSwitch GPU Registration Readiness Checks"
description: "Qualify NVIDIA HGX H100 and HGX B200/B300 boot readiness using supported software versions, Fabric Manager state and complete per-GPU registration evidence."
summary: "A read-only boot admission checklist separates NVSwitch control-plane initialization from GPU enumeration and subsequent application performance acceptance."
date: "2027-01-01T15:28:37-05:00"
category: GPU Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/nvswitch-fabric-manager-boot-registration-gate/
tags: [NVIDIA, GPUs, NVSwitch, NVLink, Fabric Manager, NVLSM, Provisioning]
content_type: Technical guide
domain: GPU node provisioning
reference_topics: [accelerators, networking, provisioning, reliability, observability, os-kernel]
---

A health check that enumerates eight GPUs and sees a running system service does not prove that an eight-GPU switched fabric is initialized. Waiting for applications to fail when they first attempt peer communication converts a node boot race or incompatible management update into lost accelerator time. A provisioning release should therefore qualify fabric registration before it admits a whole-node, switched-NVLink workload.

The scope is bare-metal, single-node NVIDIA DGX/HGX H100 and eight-GPU NVIDIA HGX B200/B300 systems. [NVIDIA Fabric Manager User Guide revision 2.6](https://docs.nvidia.com/datacenter/tesla/fabric-manager-user-guide/index.html), dated September 21, 2026, documents these generations and changed versioning conventions. The guide was reviewed January 1, 2027. The proposed commands are read-only for a permitted maintenance host, not an actual hardware or driver test. No production accelerator or scheduler was accessed. An executed synthetic fixture demonstrates a conservative readiness rule with known input states; it does not emulate NVML or Fabric Manager.

## Identify the control plane you are validating

On older NVSwitch platforms, attaching the management daemon to the kernel driver is important for switch and link initialization. H100 and later systems supporting autonomous link initialization use hardware link training, but their GPUs still need to register with the NVLink fabric before peer operation is available. A successful GPU-enumeration query cannot by itself prove that registration. NVIDIA's guide describes a GPU that does not register as losing the corresponding fabric peer capability, even though it may be available for other use cases.

Fourth-generation NVSwitch baseboards add a control-plane component, NVLink Subnet Manager (NVLSM). It performs switch-side topology and forwarding management, while Fabric Manager handles the GPU-side and management API roles. The packaged systemd startup logic distinguishes the hardware generations and starts the necessary processes. Treat those components and their underlying driver libraries as one node-image compatibility boundary. Do not infer fourth-generation configuration from third-generation service process counts.

This is a local server-baseboard readiness gate. A rack-scale NVLink domain, a service VM, shared-NVSwitch virtualization, MIG or intentionally partitioned fabric can require a different ownership and registration model. Do not apply the strict whole-baseboard roster below to those deployments without adapting and proving its scope. Likewise, NVLSM control-plane traffic is not the external Ethernet or InfiniBand data path; the admission decision for those networks is separate.

## Compare actual installed and loaded components

Before changing a cluster image, retain the signed or otherwise authenticated release manifest that the node was expected to boot. Record the baseboard and SKU, firmware, kernel, loaded NVIDIA module version, installed driver package, packaged Fabric Manager version, NVLSM package where applicable and vendor-supported compatibility matrix.

Revision 2.6 documents independent Fabric Manager semantic versioning beginning with GPU driver release 620. On branches before 620, the guide specifies the matching driver and Fabric Manager package versions. For release 620 onward, the GPU driver provides a Fabric Manager dependency library; the earlier-than-fourth-generation platforms still have a matching requirement at that library boundary. Comparing numeric major version strings of the two packages is therefore not a sufficient universal admission gate. Use the platform's documented compatibility rules and installed dependency inventory. Do not force an older package pattern on the new independent packaging model.

The following commands are examples of observations for an audited, approved staging node whose account can read device and systemd status. They make no driver, package or service changes. Check the exact binary paths and output against the installed supported release.

```bash
uname -r
cat /proc/driver/nvidia/version
nvidia-smi --query-gpu=uuid,pci.bus_id,name,driver_version --format=csv,noheader
nv-fabricmanager --version
systemctl status --no-pager nvidia-fabricmanager
systemctl cat nvidia-fabricmanager
journalctl -b -u nvidia-fabricmanager --no-pager
```

Use the host package inventory to identify the exact installation, for example a read-only `dpkg-query -W` on Debian-family systems or `rpm -qa` on RPM-family systems. Collect only the necessary package and service information into the private change record. A service failing to launch may indicate an unsupported kernel or driver combination, a missing component, a bad configuration override or a platform-specific management-device issue. NVIDIA's installation instructions distinguish the software dependencies on fourth-generation platforms; do not repair one by installing packages blindly from another release.

Compare what is actually loaded with the image manifest, not just the packages present on disk. A driver package update and a running kernel module can represent different epochs until a supported maintenance boot. `systemctl status` is evidence about process state, not fabric registration. Conversely, a transient startup query during early boot is not proof of permanent service failure.

## Verify each expected physical GPU

On an unrestricted host with the complete physical inventory visible, capture the UUID roster and detailed `nvidia-smi` fabric information for each expected GPU. GPU UUIDs are used in this procedure to avoid binding acceptance to possibly changing integer device indexes.

```bash
nvidia-smi --query-gpu=uuid,pci.bus_id --format=csv,noheader
# Repeat the next query for each independently inventoried UUID.
nvidia-smi -q -i "$expected_uuid"
```

Check the exit status, preserve the full relevant status block, and compare against the release-specific Fabric section documented by NVIDIA. For the scoped platforms, successful registration is indicated by the completed state together with the success status. An in-progress state is not accepted; a missing registration block, missing UUID or unsupported value is unresolved. Inventory must match the authenticated physical roster established during commissioning or after an authorized hardware replacement, not merely the devices returned in the same query. An old or unexpected GPU replacing a missing expected UUID is not equivalent to complete inventory.

At boot, acquire several samples within a site-defined time budget. The expected duration depends on supported platform and release; collect distributions on verified boots instead of copying an arbitrary timeout from another system. Correlate service messages with the current boot identity. A successful historical log from yesterday does not qualify the current boot, and the first positive registration observation should not supersede later evidence of a failing component. If the node outlasts the maintenance budget, leave admission withheld for diagnosis rather than configuring an infinite wait or pretending a subset is adequate.

NVIDIA documents that stopping the service can lose fabric state and that recovering coherence can involve resetting the entire participating GPU fabric. This read-only diagnostic intentionally does not include restart, reset, firmware operations, configuration edits or scheduling mutations. A recovery must be separately approved and conducted on a drained node with the vendor's exact model-specific procedure, with workloads stopped and state retained. Never reset a GPU as a reaction to a failed collection query on a running allocation.

## Exercise the admission decision independently

The following synthetic records represent normalized review findings, not terminal output. The decision requires an independent expected roster, the current boot, a validated manifest and service evidence; missing, duplicate and stale records are held. The Python fixture deliberately does not parse NVIDIA command output, because that formatting and normalization should themselves be qualified against the selected driver release.

```python
def ready(expected, rows, boot, *, service_ok, manifest_ok):
    expected = set(expected)
    if not expected or not service_ok or not manifest_ok:
        return False
    found = set()
    for uuid, state, status, epoch in rows:
        if (uuid not in expected or uuid in found or epoch != boot
                or state != "Completed" or status != "Success"):
            return False
        found.add(uuid)
    return found == expected

ids = {"g-a", "g-b", "g-c"}
rows = [(g, "Completed", "Success", "boot-current") for g in sorted(ids)]
ok = lambda data, **kw: ready(ids, data, "boot-current",
                             service_ok=kw.get("service_ok", True),
                             manifest_ok=kw.get("manifest_ok", True))
assert ok(rows)
assert not ok(rows[:-1])
assert not ok(rows + rows[:1])
assert not ok(rows[:-1] + [("g-x","Completed","Success","boot-current")])
assert not ok(rows[:-1] + [("g-c","In Progress","N/A","boot-current")])
assert not ok(rows[:-1] + [("g-c","Completed","Success","boot-old")])
assert not ok(rows, service_ok=False)
assert not ok(rows, manifest_ok=False)
print("one complete roster admitted; seven invalid rosters or gates held")
```

The local synthetic execution printed the final message. The three labels and epochs are invented for this test; production commissioning requires the full appropriate physical roster. There is no measured boot duration or NVLink throughput in this example.

## Require the next acceptance layer

A fully registered fabric with a compatible, running management stack is an admission prerequisite, not the full acceptance result. Once the node has passed the control-plane gate, run the separately approved peer capability and directional transfer checks, then a representative correct multi-GPU operation. Compare to the accepted topology baseline for that exact SKU and software release. Explicitly verify device visibility and placement through the scheduler allocation after admission, rather than granting acceptance on the administrative host alone.

Retain the prior qualified node image and its dependencies. If a candidate fails registration or software compatibility, retain the failure evidence, keep the staging node out of general allocations, and restore the known-good image under the existing maintenance procedure. Re-establish the roster, state and application correctness before returning it to service. The real decision is whether the platform can repeatedly deliver the expected switched fabric to user allocations, not whether an operator has successfully made a systemd unit show green.

Related: [NVIDIA driver and kernel upgrade release unit](/writing/nvidia-driver-kernel-upgrade-release-unit/), [GPU peer-memory pair acceptance](/writing/gpu-peer-memory-pair-admission-matrix/) and [GPU rank affinity contract](/writing/gpu-rank-affinity-contract/).
