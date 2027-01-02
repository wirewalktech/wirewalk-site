---
layout: post
title: "Qualify RDMA connection-manager event ownership before scaling endpoint churn"
seo_title: "RDMA CM Event Lifecycle: Connection Churn Acceptance"
description: "Distinguish connection events, status, private-data ownership, acknowledgement and teardown from data-path completion in an HPC RDMA acceptance test."
summary: "An independently executed ownership oracle demonstrates missed and duplicate acknowledgements, status failures and per-identity teardown eligibility."
date: "2027-01-01T23:31:36-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/rdma-cm-connection-event-ownership-qualification/
tags: [HPC, RDMA, InfiniBand, RoCE, Networking, Reliability, Acceptance]
content_type: Technical guide
domain: HPC networking and fabrics
reference_topics: [networking, reliability, benchmarking, architecture-procurement]
---

A training service or parallel storage client that repeatedly establishes RDMA connections exposes a different reliability boundary from one that holds a fixed set of queue pairs for an entire job. A reconnect loop can create or destroy numerous connection-manager identities. If an event is delivered but never acknowledged, a later teardown can block. If however a service acknowledges the event and retains a borrowed pointer from it, it may refer to invalid memory. Both failures can look like a fabric outage in a dashboard that reports only the number of established connections.

The [librdmacm rdma_get_cm_event manual](https://man7.org/linux/man-pages/man3/rdma_get_cm_event.3.html), [rdma_ack_cm_event manual](https://man7.org/linux/man-pages/man3/rdma_ack_cm_event.3.html), [rdma_destroy_id manual](https://man7.org/linux/man-pages/man3/rdma_destroy_id.3.html) and [rdma_resolve_route manual](https://man7.org/linux/man-pages/man3/rdma_resolve_route.3.html) retrieved January 1 describe the upstream rdma-core API (manual snapshot December 13, 2026). This procedure applies those interface obligations, not a claim that a particular installed transport or distribution release has passed. Record the deployed rdma-core package version, app build, NIC firmware and provider. The executed fixture below is an independent Python state and ownership model, not an RDMA connection, provider test or performance measurement.

## Treat each event as a resource

The usual client-side asynchronous sequence resolves an address, resolves a route, then initiates connection setup. Call return and event status are separate. An API submission that succeeds need not mean the asynchronous operation has finished. An event may arrive carrying a nonzero status, including errors that do not fit a single errno convention. The exact event sequence depends on the connection role and transport. The active side's route is not the passive side's listening identity. On a connect request, identify the newly created connection ID and listener separately; do not accidentally destroy the listener when a peer fails.

Record an application-owned generation identifier when establishing or reconnecting a logical endpoint. An ID pointer may be reused by an allocator after release; never rely on its printed address as a persistent identity. Record the internal attempt ID, local service role, expected peer identity and approved rail in an immutable local connection record. A peer-supplied private-data field is input, not a trusted peer identity by itself. Validate length before parsing it and use the application protocol's authentication or trusted provisioning boundary separately.

The event structure belongs to the connection manager until acknowledgement. The manual specifically describes private-data memory being released along with its event, and notes that the available length can exceed the amount provided by the peer because padding is possible. Therefore define the application message format with its own explicit length and version contract; copy only bounded, validated fields into owned memory before acknowledgement. Do not queue an event pointer in a background worker and acknowledge in the receiver. Queue the independently owned record instead. No parsing failure should skip the acknowledgement obligation for an event already obtained successfully.

| Observation | Interpretation boundary |
| --- | --- |
| Successful address request | API accepted the request; confirm corresponding event |
| Address resolution success event | Address resolution completed, not application traffic delivered |
| Route resolution success event | Route information resolved, not remote workload acceptance |
| Established event | Connection established at CM layer, not remote result integrity |
| Every delivered event acknowledged | Event ownership reconciled, not all sends completed |
| Identity destroyed | CM object released, not proof of application-level checkpoint commit |

Instrument the lifecycle with separate counters per attempt and event kind. A channel can be shared among identities, so a channel-wide tally is a useful invariant but not enough to discover which identity is preventing destruction. A successful get creates exactly one acknowledgement obligation. A failed get does not. Distinguish controlled shutdown from unknown or terminal error events in the ledger. Retain an error code and bounded event classification instead of storing raw peer-private fields in a central log. Include a monotonic elapsed clock so concurrent events can be analyzed without assuming wall-clock agreement.

## Execute a bounded ownership oracle

This fixture describes one simplified active connection sequence and one failed address event. It uses synthetic integer event numbers, not memory addresses, and does not implement rdma-core's channel, event dispatch, C pointer lifetime, asynchronous operation or connection state machine for every transport. It reconciles a deliberately narrow event policy. The notion of teardown-safe means only that this model has no outstanding events for the ID; actual destruction requires more conditions, including the application's QP and data-path teardown contract.

Save as cm_ledger.py:

```python
from dataclasses import dataclass
@dataclass
class Event:
    number: int
    cmid: str
    kind: str
    status: int = 0
    data: bytes = b""
class Ledger:
    def __init__(self):
        self.held = {}
        self.acked = set()
        self.state = {}
        self.saved = {}
    def receive(self, e):
        if e.number in self.held or e.number in self.acked:
            raise ValueError("duplicate delivery identity")
        self.held[e.number] = e
    def acknowledge(self, n):
        e = self.held.pop(n)
        self.acked.add(n)
        # Deliberate owned copy before release (model only).
        self.saved[n] = (e.cmid, e.kind, e.status, bytes(e.data))
        if e.status:
            self.state[e.cmid] = "error"
        elif e.kind == "ADDR_RESOLVED":
            self.state[e.cmid] = "address"
        elif e.kind == "ROUTE_RESOLVED" and self.state.get(e.cmid) == "address":
            self.state[e.cmid] = "route"
        elif e.kind == "ESTABLISHED" and self.state.get(e.cmid) == "route":
            self.state[e.cmid] = "established"
        else:
            self.state[e.cmid] = "unexpected"
    def teardown_safe(self, cmid):
        return all(e.cmid != cmid for e in self.held.values())
l = Ledger()
for e in (Event(1,"a","ADDR_RESOLVED"),Event(2,"a","ROUTE_RESOLVED"),
          Event(3,"a","ESTABLISHED",data=b"v1"),Event(4,"b","ADDR_RESOLVED",-1)):
    l.receive(e)
    if e.number != 3:
        l.acknowledge(e.number)
assert not l.teardown_safe("a")
print("a before ack:",l.state["a"],"teardown-safe",l.teardown_safe("a"))
l.acknowledge(3)
assert l.saved[3][-1] == b"v1"
assert l.teardown_safe("a") and l.state["a"] == "established"
print("a after ack:",l.state["a"],"owned data",l.saved[3][-1].decode())
assert l.state["b"] == "error" and l.teardown_safe("b")
print("b after failed event:",l.state["b"],"teardown-safe",l.teardown_safe("b"))
try:
    l.acknowledge(3)
except KeyError:
    print("duplicate acknowledgment refused")
else:
    raise AssertionError("double ack escaped")
print("delivered=4 acknowledged=",len(l.acked)," outstanding=",len(l.held),sep="")
```

```console
$ python --version
Python 3.12.16
$ PYTHONDONTWRITEBYTECODE=1 python cm_ledger.py
a before ack: route teardown-safe False
a after ack: established owned data v1
b after failed event: error teardown-safe True
duplicate acknowledgment refused
delivered=4 acknowledged=4 outstanding=0
```

The positive case shows the event must be reconciled before the model allows the CM identity to be torn down. The failed event still has an acknowledgement obligation. The retained private value comes from an owned snapshot, not a borrowed buffer. In C an implementation must actually allocate or use adequate owned storage and copy before calling acknowledgement; Python immutable bytes are only a representation of that ownership decision. The duplicate negative case is rejected within the model, not executed as an invalid rdma-core call. A real implementation must prevent double acknowledgement, not demonstrate it on live hardware.

## Stage endpoint generations separately from workload completion

Before a hardware qualification, capture two staging identities on the supported provider, one known-good configuration and a candidate build. Use an approved isolated fabric lane, disposable endpoints and small bounded messages. Acquire the lab owner’s allocation; reserve the expected source and destination interface and compare the actual post-resolution path against the admission plan. Use reviewed application instrumentation in the client and server rather than enabling global packet capture. Obtain package evidence using commands appropriate for the node's packaging system:

```bash
uname -r
rpm -q rdma-core libibverbs librdmacm
# Debian-family systems instead:
dpkg-query -W rdma-core libibverbs1 librdmacm1
rdma link show
ibv_devices
```

These are proposed read-only inventory commands, not executed for the fixture. Package names vary by distribution. Neither an installed package nor a link inventory proves that the application uses a particular HCA port or transport. Capture the application's effective linked libraries and configured bind address, then confirm the resolved endpoint from an authorized app trace before starting the churn test.

Begin with one connection, transfer a test payload with a sequence and digest, read back authorization and completion at both peers, then disconnect using the application’s supported teardown sequence. Assert the event ledger has no unacknowledged events, the data-path completions have been reconciled, and any registered buffers and completion queues can be safely released according to their own contract. Destruction of an RDMA CM ID can block while its events remain unacknowledged; do not destroy from the only event consumer while it still holds a relevant event. Distinguish an event channel’s work from CQ polling. Closing an event channel is not a supported workaround for bypassing an owned event.

Repeat a predeclared limited number of normal close/reconnect cases and collect count of attempts, established events, event acknowledgements, disconnect outcomes, completed application payloads and open generations. Also schedule separate controlled negative cases, such as a connection to an approved staging endpoint with the intended receiver not started. Expect a failed or rejected attempt, acknowledge the resulting event, and release only the failed generation. Never deliberately corrupt event structures or induce a provider hang on shared nodes. A timeout must be bounded by the test harness and must become an explicit failure, never an invitation to abandon outstanding ownership accounting.

## Interpret and accept the churn test

A useful performance observation is successful application operations per attempted connection across matched workloads with the same identity and message policy. Report median and tail elapsed time for establishment separately from transfer and teardown. Count all failed attempts in the denominator. Do not classify a fast error as a connection success. Capture outstanding obligations on timeout, peer identity mismatch, unexpected event ordering and application digest mismatch distinctly. A long teardown with an unreconciled event narrows the investigation to the ownership path before an architect changes switches or buys additional NICs; it does not prove the fabric is healthy.

Compare the candidate with the prior supported build using the same allocation, firmware, port and workload sequence, including the same negative cases. Require exact reconciliation of delivered and acknowledged events per generation, no duplicate ownership, bounded clean shutdown, authenticated expected peer and valid application payload. Keep raw application-private data out of centralized evidence. Separate vendor-supported maximum resource counts from what was actually measured in the approved cohort. If a candidate fails, stop new test attempts, preserve its ledger, allow the approved shutdown path to recover resources, and withdraw the candidate release or route from further tests. Repeat the known-good test after rolling back the application or library in the isolated pool; never restart shared services or modify production routing simply to validate this procedure.

Related engineering guides: [RDMA asynchronous fatal event recovery](/writing/hpc-rdma-async-event-recovery-qualification/), [CQ notification rearming and draining](/writing/rdma-cq-notification-rearm-drain-acceptance/), and [RoCEv2 GID, VLAN and MTU qualification](/writing/rocev2-gid-vlan-mtu-validation/).
