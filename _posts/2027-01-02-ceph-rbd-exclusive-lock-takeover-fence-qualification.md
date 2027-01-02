---
layout: post
title: Qualify Ceph RBD exclusive-lock takeover before restarting an HPC volume writer
seo_title: "Ceph Squid RBD Exclusive Lock: Writer Takeover and Blocklist Acceptance"
description: Validate Ceph RBD cooperative lock transitions, stale-writer fencing, OSD map evidence and application readback before restarting HPC volume workloads.
summary: A bounded evidence model distinguishes a complete fenced takeover from an unlock-only handoff; staged acceptance tests separate RBD serialization from single-writer ownership.
date: "2027-01-02T07:33:42-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ceph-rbd-exclusive-lock-takeover-fence-qualification/
tags: [HPC, Ceph, RBD, Storage, Fencing, Recovery, Checkpoint]
content_type: Technical guide
domain: HPC block storage reliability and writer recovery
reference_topics: [storage, reliability, architecture-procurement, benchmarking]
---

AI preprocessing pipelines and small services supporting HPC workflows often attach a block device as single-writer scratch or a private checkpoint volume. In a highly available deployment, two machines might be able to reach that image even though the service manager should attach it to only one writer. When the first host stops heartbeating, a controller may attempt to restart the service on the second node. Absence of a heartbeat does not prove absence of writes. A slow or partitioned old host could regain access just as the recovery process begins modifying the filesystem or block layout.

For Ceph Squid, the 19.x release family, the [RBD exclusive lock documentation](https://docs.ceph.com/en/squid/rbd/rbd-exclusive-locks/) separates graceful cooperative lock transitions from ungraceful takeover with storage-side fencing. It describes a sequence involving the old client identity, monitor-coordinated blocklisting, a corresponding OSD map update and subsequent acquisition by the new client. The documented default image feature is configurable; inspect each actual image rather than infer from the creation date. This guide is about the application ownership boundary of a single RBD image, not about shared-filesystem concurrency or Ceph's distributed placement correctness. The local model below verifies an evidence contract, not a real Ceph transition.

## Distinguish three separate guarantees

An RBD exclusive-lock feature can serialize updates to RBD's internal structures. Object-map and fast-diff depend on this feature; disabling it as an expedient rollback can remove needed behavior. Crucially, Ceph's cooperative locking mode can pass the lock back and forth among live clients. It does not imply that an ordinary filesystem on the block device has safe simultaneous writers. The problem may be sequentially interleaved, perfectly serialized, logically incompatible writes. Preserve an independent single-writer ownership protocol at the service or volume manager level.

Ceph documents an explicit exclusive mode for disabling automatic lock transitions, exposed by the RBD device map option --exclusive; see the [Squid RBD CLI reference](https://docs.ceph.com/en/squid/man/8/rbd/). Establish the supported mapping path, feature set and client capabilities for the intended driver and client version. For an orchestrated volume, check its documented access and locking semantics rather than changing a manually mapped device under the orchestrator. The example procedure below is for an isolated administrator-controlled Linux krbd laboratory path, not a command sequence to run against an attached production volume.

Storage-level fencing is a third boundary. The old client can lose an exclusive lock gracefully by stopping writes, flushing caches and releasing the lock, or lose access through an ungraceful takeover. In the latter case, successful break/acquisition must be supported by evidence that the old client is fenced on the storage path. The documentation describes the monitor initiating blocklisting and completing the associated OSD map update before the new client breaks the old lock and writes. A stale local process handle, scheduler job ID or orchestration lease alone is not evidence that a previously attached device cannot send requests.

```text
writer A (old)             monitor / OSDs               writer B (new)
    |                            |                           |
loss of service heartbeat       |                        request takeover
    |       not proof of death  |                           |
    +----- old identity ----->  blocklist                  |
                     OSD map update / fence  ------------> |
    |     blocked storage I/O  |                        acquire lock
    X                            |                        verify lease
                                                          new writer
                                                     validated readback
```

The actual timing and source of the old-client evidence matter. Several installations reuse compute IP addresses, and an application process can restart within a node. Record the appropriate Ceph client instance/address and map generation using the approved cluster instrumentation. Do not equate a hostname alone with a specific client instance, and do not claim a storage fence from an application log that merely reports a timeout. Blocklisting is capability-controlled. The RBD document notes that the necessary blocklist permission is part of the recommended profile rbd capability; qualify scoped Ceph identities for your environment rather than broadly escalating privileges.

| Gate | Required evidence |
| --- | --- |
| Intended access contract | One application writer; distinct per-client identity and lease generation where supported |
| Image configuration | Exact image ID, pool/namespace, feature bits, client kernel/librbd and mapping mode |
| Graceful path | Quiesced writer, successful flush and release, ownership handoff and readback |
| Ungraceful path | Old client identity, blocked storage access/OSD epoch, new lock acquired after storage fence |
| Application path | New writer ownership before accepting a write; checked generation and digest |
| Recovery decision | Old instance tested stale, valid restart, no contradictory write evidence |

The admission model intentionally demands the stronger ungraceful path with independent evidence. A gracefully stopped writer uses a different valid decision branch; do not require a blocklist event in that case and do not claim a graceful release when an old host is merely unreachable.

## Verify a bounded takeover evidence checker

The standard-library model accepts an explicitly ordered event sequence from a synthetic ungraceful failure and rejects missing fencing, premature writes, acceptance of stale requests and lack of restart readback. It uses one old client and one new client with all event order supplied as a fictional trace. It does not interact with Ceph, simulate OSD map propagation, discover clients or prove availability. In production an evidence collector would need real client and image identity, scope and trustworthy causal ordering, rather than just the event names in this model.

Save as rbd_fence_gate.py.

```python
# Application takeover evidence oracle; not a Ceph implementation.
def gate(events):
    pos = {name: i for i,name in enumerate(events)}
    if len(pos) != len(events):
        return "duplicate_event"
    prereq = ["ungraceful_loss", "old_client_identified",
              "old_client_blocklist", "osdmap_applied",
              "new_lock", "new_writer_lease", "new_write",
              "old_client_probe_rejected", "application_readback"]
    if "old_write_accepted" in pos:
        return "stale_writer"
    if any(x not in pos for x in prereq):
        return "missing_evidence"
    order = [pos[x] for x in prereq]
    if order != sorted(order):
        return "out_of_order"
    return "PASS"

positive = ["ungraceful_loss","old_client_identified",
    "old_client_blocklist","osdmap_applied","new_lock",
    "new_writer_lease","new_write","old_client_probe_rejected",
    "application_readback"]
cases = [
    ("complete_takeover",positive,"PASS"),
    ("unlock_only",[x for x in positive if x!="old_client_blocklist"],"missing_evidence"),
    ("early_writer",positive[:3]+[positive[6]]+positive[3:6]+positive[7:],"out_of_order"),
    ("stale_resumed",positive+["old_write_accepted"],"stale_writer"),
    ("no_readback",positive[:-1],"missing_evidence"),
]
for name,events,expected in cases:
    result=gate(events)
    assert result==expected,(name,result)
    print(name,result)
```

```console
$ python rbd_fence_gate.py
complete_takeover PASS
unlock_only missing_evidence
early_writer out_of_order
stale_resumed stale_writer
no_readback missing_evidence
```

The model has been executed locally. A passing sequence requires every listed gate in the order stated for this chosen procurement policy. Real monitoring timestamps taken from different hosts are not necessarily comparable enough to infer that ordering. Capture service-acknowledged transitions, OSD map evidence and causal references. The final old-client probe is treated as additional proof in this policy, not a substitute for the earlier fencing requirement.

## Qualify the actual lab image and client

Set aside two isolated client hosts and a disposable, dedicated Ceph test pool/image under an approved test administrator. Use no data shared with another workload, no customer or production image, and no co-hosted client workload that could be affected by blocklisting. Confirm the cluster's reset plan, expected authorization, client identity and blocklist scope before intentionally testing loss of a writer. A test may not be safe if the client shares transport identity with unrelated mappings. Keep the cluster monitoring operator available and use a small fixed data budget with a bounded test deadline.

The following are proposed read-only discovery commands for the staged test image; they have not been run against a Ceph cluster in this work. The exact syntax for the deployed RBD release is documented in the Squid CLI reference. Use a securely configured test identity, not a copied key or a broad administrator identity.

```bash
ceph --version
rbd info test-hpc/volume-canary --format json
rbd status test-hpc/volume-canary --format json
rbd device list --format json
```

Record status from both clients and the Ceph-side observations. Status/watchers do not by themselves show whether a filesystem write is authorized or whether the current lock holder can safely take over. Check the lock feature and the client's actual requested mode; image-level default configuration can be overridden when creating an image. The [Squid RBD configuration reference](https://docs.ceph.com/en/squid/rbd/rbd-config-ref/) documents configurable RBD parameters. Do not infer kernel-client behavior from a librbd-only setting. Do not use advisory RBD lock commands in place of the exclusive-lock mechanism; the exclusive-lock documentation explicitly notes their incompatibility.

Test three scenarios separately with the same image configuration and fresh application generation.

1. In the healthy reference, use one mapped client, an exclusive single-writer service lease and bounded offset/generation records. Write a random or deterministically generated non-sensitive test payload, flush it as appropriate to the tested client path, and record its expected digest. Read it back before changing ownership.
2. For graceful handoff, quiesce the first application, flush its data, unmount if a filesystem is involved and release its mapping through the documented controller path. Confirm that the successor acquires ownership and reads the complete prior generation before it writes a new generation. A clean stop that never flushed the actual data path is not the same as a proved graceful handoff.
3. For ungraceful handoff, use only an approved isolated fault harness that removes or suspends the old client's normal release path while preserving the ability to test its stale identity. Obtain monitor/OSD epoch and client evidence of fencing, confirm acquisition by the replacement, and validate the successor's application lease. Use a canary read or platform-approved bounded write probe from the old identity under the fault harness and require rejection; avoid a live filesystem or unbounded stale writes. Do not perform manual lock breaking or blocklist manipulation to force a pass.

Take explicit recovery checkpoints at start, handoff, post-fence acquisition, first admitted successor write and application readback. A bad recovery attempt must be stopped rather than followed by a second writer. Remove stale mappings only through the documented safe release sequence after the operator has confirmed quiescence. If the fault scenario needs a reset of blocklists, the cluster operator must own that reset and verify no stale clients can regain access; never clear a blocklist simply because a test timer expired.

The test does not prove higher-level filesystem repair or previous writes surviving every power loss. Qualify filesystem recovery separately, with its own safe disposable image and known-answer validation. A raw canary ledger is useful precisely because it avoids interpreting a successful filesystem mount as proof of record integrity.

## Turn evidence into an architecture decision

For a service with an explicit recovery-time objective, record time to detection, old-client fencing, new acquire, first valid I/O and application validation separately. Include failed attempts and timeouts in denominators; exclude no interval merely because no writes were admitted. Collect target Ceph health, storage pressure, monitor availability, map generation and network/host topology. A favorable idle control does not establish a bound in the intended degraded state. Use the application's recovery point and state verification, not only a volume attach timestamp, to characterize usable recovery.

If single ownership cannot be proved, keep the original service offline and hold successor writes pending the administrator's recovery decision. A clean lease handoff in the orchestrator is not itself a successful storage-fence test. Conversely, successful Ceph storage fencing is insufficient if the application is still accepting stale generation data through another channel. For shared distributed scientific data, a CephFS or another shared-filesystem design may have application-appropriate concurrency semantics; do not convert a private block volume into a shared writer mount. See [CephFS MDS standby replay failover acceptance](/writing/cephfs-mds-standby-replay-failover-acceptance/) for the separate metadata-service problem and [distributed checkpoint restart testing](/writing/distributed-ai-checkpoint-storage-restart-testing/) for application-level recovery.
