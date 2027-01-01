---
layout: post
title: "NVMe/TCP discovery and path identity: test admission before mounting storage"
seo_title: "NVMe-oF TCP Discovery and Path Identity Acceptance"
description: "Verify NVMe/TCP discovery records, host source routes, subsystem and namespace identities, and controller-specific rollback with nvme-cli 2.13."
summary: "A non-destructive acceptance method for NVMe-over-Fabrics discovery and connection admission that separates advertised subsystem endpoints, live controllers, independent paths and namespace identity."
date: "2027-01-01T16:39:08-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/nvmeof-discovery-path-identity-acceptance/
tags: [HPC, NVMe-oF, NVMe/TCP, Linux, Storage networking, Acceptance testing]
content_type: Technical guide
domain: HPC infrastructure
reference_topics: [storage, networking, reliability, architecture-procurement]
---

An NVMe/TCP storage design can pass a device-discovery smoke test while using the wrong source network on both paths, reaching the wrong subsystem, or admitting namespace identities that are not in the intended inventory. The connection procedure should enforce an explicit manifest before handing any block device to a filesystem or application.

## Scope and preconditions

This procedure is for `nvme-cli` **2.13** on a reserved Linux staging initiator attaching only a site-owned lab subsystem. The pinned command references are linked below. Verify the actual utility version (`nvme version`), kernel transport, NICs, security settings, native multipath policy and the target's authorized host mapping before using the commands. Different versions or distributions may alter options and automatic configuration behavior. No commands should run on a production storage host. The individual discovery and connection operations interact with the approved test target; they are not read-only operations on the network.

Before visiting the target, the authorized storage operator provides the exact discovery endpoint, allowed subsystem NQN, target transport address and service ID for each path, required initiator source address/interface, independent physical route/failure domain, expected namespace identifiers, authentication/TLS policy and explicit rollback owner. Use the real site-assigned host NQN; do not spoof it or change the identity to work around access controls. Do not expose these values publicly. The target must be disposable or expressly authorized for attachment, with no automatic mounting/service consumer on the test initiator and no existing connections to the test subsystem. If attachment triggers unmanaged multipath, provisioning, or auto-registration behavior, stop and have the platform owner establish a safe lab.

## Record the admission manifest

For each desired path, model the transport tuple and physical domain. The following is an original conceptual topology; the symbols are placeholders, not live endpoints.

| Initiator path | Expected target | Failure domain |
|---|---|---|
| Host source H1, interface I1 | Target A, transport service P, subsystem S | Rack fabric A |
| Host source H2, interface I2 | Target B, transport service P, subsystem S | Rack fabric B |

Both paths should expose the agreed test namespace identity when they are intended to be multipath access to the same namespace. Merely seeing two controller names does not establish two independent physical failure domains. The design's storage target placement and fabric topology must support the independence assertion.

Save pre-test evidence from the reserved host:

```bash
nvme version
nvme list-subsys -o json
nvme list -o json
lsblk -o NAME,TYPE,SIZE,MOUNTPOINTS
ip route get "$DISC_ADDR" from "$HOST_ADDR"
```

Validate the actual route and interface against the operator's plan and repeat for each **target** address before connecting, not just the discovery endpoint. Confirm the host's routing policy and enough separation of the physical path to support the stated failure domains. The Linux IP route query is a route lookup, not actual transport throughput or reachability testing. Capture the approved preexisting namespace/controller inventory and assign a new dedicated capture directory with restricted permissions.

## Enumerate only the intended discovery service

Use exactly the discovery address and port assigned by the operator. The command below illustrates the CLI's explicit addressing and config selection, without specifying credentials. Use only after matching the target security policy and the installed tool options. Do not pass credentials on a command line or fall back to an unsecured transport. For a security mode requiring additional parameters, have the owner use the tested secure invocation instead of the following template.

```bash
nvme discover --transport=tcp --traddr="$DISC_ADDR" \
  --trsvcid="$DISC_PORT" --host-traddr="$HOST_ADDR" \
  --host-iface="$HOST_IFACE" --config=none --no-nbft \
  --output-format=json > discovery-path.json
```

The pinned v2.13 discovery reference defines `--config=none`, `--no-nbft` and explicit addressing options. Verify that these suit the test initiator's management policy. In the absence of the persistent-controller option, ordinary discovery is intended to retrieve the discovery log and remove its temporary discovery controller; confirm the before/after inventory rather than relying on this behavior for cleanup. Discovery may include referrals or additional endpoints; assess them against the explicit site inventory. An unexpected record is an investigation, not permission to auto-connect.

Check the exact allowed NQN, transport type, address family, target address/service and expected matching records for each path. Discovery output is the target's advertisement at the time of the request, not a connected data-path result or an independent authorization guarantee. Avoid `connect-all`, wildcard enumeration of unapproved servers and changing host identity.

## Connect one exact path at a time

If the operator confirms security and known-answer discovery evidence, attach the approved endpoint in the lab. This is a state-changing operation that creates an I/O controller and potentially local block devices; do not run if the host cannot guarantee non-use by other software. The following is the explicit-address template for the preapproved environment, not a general instruction to bypass configured security.

```bash
nvme connect --transport=tcp --nqn="$SUBSYSTEM_NQN" \
  --traddr="$TARGET_ADDR" --trsvcid="$TARGET_PORT" \
  --host-traddr="$HOST_ADDR" --host-iface="$HOST_IFACE" \
  --config=none
nvme list-subsys -o json
nvme list -o json
lsblk -o NAME,TYPE,SIZE,MOUNTPOINTS
```

The version-pinned [connect documentation](https://github.com/linux-nvme/nvme-cli/blob/v2.13/Documentation/nvme-connect.txt) describes additional options including TLS and keyring support. Keep the site-approved authentication, trust and encryption requirements for *both* discovery and connection. An unconfigured security mode in the displayed template does not waive those requirements. If the test cannot establish an approved secure connection, retain the failure evidence and stop.

Compare newly created controllers and live path records with the exact expected subsystem and source/target tuples, inspect their sysfs transport/path information as appropriate for the kernel, and resolve the NVMe namespace identity through the site's approved non-destructive identification commands (`nvme id-ns` for the verified test namespace device where supported, or the corresponding kernel sysfs identifiers). Capture stable identifiers provisioned by the target (for example UUID or NGUID when present), namespace ID, size and format. Do not equate a controller's transient name with a namespace identity or assume NSID alone is a global identifier. A subsystem may expose more than one namespace; verify the full expected inventory and fail closed on extras. A data read/write or ANA failover test is a separate authorized activity, not part of connection-only acceptance.

Only after the first path passes, repeat connection admission for the second approved route. Compare host interface/source and target on both, and correlate to the independent physical fabric evidence. Stop if an identity is absent, duplicates an unexpected path, or the second connection does not produce the intended topology.

## Validate the normalized evidence

This small local fixture shows how to reject a correct advertised subsystem whose actual path is wrong. Records are synthetic, manually normalized tuples; this is not a raw `nvme-cli` schema parser and no storage transport was accessed.

```python
expected = {
    ("S", "tcp", "T1", "4420", "H1", "I1", "fabric-a"),
    ("S", "tcp", "T2", "4420", "H2", "I2", "fabric-b"),
}
expected_namespaces = {("S", "NS1", "namespace-uuid-1")}

def gate(paths, namespaces):
    if len(paths) != len(set(paths)) or set(paths) != expected:
        return "FAIL live path set"
    if len({p[-1] for p in paths}) != len(paths):
        return "FAIL shared domain"
    if len(namespaces) != len(set(namespaces)) or set(namespaces) != expected_namespaces:
        return "FAIL namespace set"
    return "PASS normalized connection evidence only"

paths = sorted(expected)
print("complete:", gate(paths, list(expected_namespaces)))
bad = list(paths[1])
bad[4] = "H1"
bad[5] = "I1"
print("wrong source:", gate([paths[0], tuple(bad)], list(expected_namespaces)))
print("missing path:", gate(paths[:1], list(expected_namespaces)))
print("wrong identity:", gate(paths, [("S", "NS1", "other")]))
print("duplicate path:", gate(paths + paths[:1], list(expected_namespaces)))
```

Local execution against the synthetic records:

```console
complete: PASS normalized connection evidence only
wrong source: FAIL live path set
missing path: FAIL live path set
wrong identity: FAIL namespace set
duplicate path: FAIL live path set
```

A real collector must obtain the source/path information and topology evidence independently, distinguish discovery records from actual kernel objects, and verify target namespace identifiers. This fixture does not establish storage performance, security, correctness of I/O or failover.

## Roll back the exact connections

Keep all test devices unmounted, unformatted and unused. Before cleanup, have the authorized operator confirm that the specific controller was created by this test, has no consumers and is safe to remove. The v2.13 disconnect command supports addressing a controller device; disconnecting by NQN can remove all controllers associated with that subsystem and must not be used as a broad cleanup here.

```bash
# NEW_CONTROLLER is the operator-confirmed test controller, e.g. nvmeX.
nvme disconnect --device="$NEW_CONTROLLER"
nvme list-subsys -o json
nvme list -o json
lsblk -o NAME,TYPE,SIZE,MOUNTPOINTS
```

Repeat for other confirmed controllers added by the test, never controllers merely matching a guessed ordinal. If unexpected device use or controller state prevents safe cleanup, stop and escalate rather than force removal. Verify that the post-test controller and namespace inventory returns to the pre-test baseline and that no persistent discovery controller or automated reconnection remains.

Require manifest agreement, approved security settings, correct namespace inventories, independently verified route topology and clean restoration before marking discovery and connection admission accepted. Qualify failover, integrity and throughput separately using a controlled data-plane test; a successful connect command is not sufficient for any of those claims.

### Primary references

- [linux-nvme nvme-cli v2.13 discover reference](https://github.com/linux-nvme/nvme-cli/blob/v2.13/Documentation/nvme-discover.txt).
- [linux-nvme nvme-cli v2.13 connect reference](https://github.com/linux-nvme/nvme-cli/blob/v2.13/Documentation/nvme-connect.txt).
- [linux-nvme nvme-cli v2.13 list-subsys reference](https://github.com/linux-nvme/nvme-cli/blob/v2.13/Documentation/nvme-list-subsys.txt).
- [linux-nvme nvme-cli v2.13 disconnect reference](https://github.com/linux-nvme/nvme-cli/blob/v2.13/Documentation/nvme-disconnect.txt).

### Related Wirewalk references

- [NVMe controller and namespace identity management](/writing/nvme-controller-namespace-identity-management/).
- [NVMe multipath ANA failure validation](/writing/nvme-multipath-ana-failure-validation/).
- [Wirewalk Reference Library](/library/).
