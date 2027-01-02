---
layout: resource
title: "HPC fabric route capacity audit"
seo_title: "HPC Fabric Route Capacity Audit: Normal and Failure-State Traffic Matrix"
description: "Audit explicit directed link paths and simultaneous workload demands against reviewed capacity budgets in normal and degraded HPC fabric scenarios."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable fabric acceptance tool
permalink: /guides/fabric-route-capacity-audit/
---

A dual-spine fabric can satisfy its aggregate bandwidth target when both spines are available yet overload one surviving egress when a link or switch fails. Counting ports or dividing total advertised throughput by the number of jobs is not evidence that the intended training, checkpoint and staging streams fit the paths they will actually use. This offline audit checks **explicit routed demands** in individually declared normal and degraded scenarios. It counts offered rate against every directed hop, makes unadmitted traffic visible and detects an assumed path through an unavailable link.

Download the [Python route capacity audit](/assets/lab-tools/fabric-route-capacity-audit.py), [synthetic JSON fixture](/assets/lab-tools/fabric-route-capacity-fixture.json) and [MIT license](/assets/lab-tools/LICENSE.txt). Python 3 standard library only; the program reads a bounded local JSON file, emits a JSON report and does not contact switches, modify routing, monitor counters or execute workloads.

## Freeze the offered load and routing contract

Start with a sanitized topology diagram and link IDs from the commissioned switch and NIC inventory. Represent every direction independently, including any shared egress involved in storage or cluster traffic. Parallel members need separate link IDs; reverse traffic deserves its own directional demand and path. A link budget is the *approved usable rate* after protocol overhead, other reservations and an engineering margin, not automatically the port's raw line rate. Use consistent decimal Mbit/s values rounded down for budgets and up for requirements. If the topology shares a physical resource (e.g. a half-duplex or shared internal capacity), the independent directed budgets do not prove that constraint; review it separately. Do not represent a LAG as both an aggregate and its members in the same path.

Use one traffic matrix for the frozen simultaneous workload interval, keeping demands identical across the required scenarios. For example, training all-to-all traffic and concurrent storage writes from a rack may be independent demands even if they originate at the same leaf. Capture expected direction, offered traffic rate at the chosen network accounting boundary and the corresponding workload correctness and timing SLO. If the degraded-state contract permits lower admission, document it in a separate revision rather than making the original demand silently disappear. Run separate files for other concurrently required traffic matrices; report them all.

The IETF's [RFC 2992](https://www.rfc-editor.org/rfc/rfc2992.html), an informational analysis published November 2000, models hash-threshold equal-cost multipath selection and the disruption caused by changing a next-hop set. Uniform flow hashing does not imply equal byte-rate distribution when a few individually heavy flows are present. The [RFC 6438 discussion](https://www.rfc-editor.org/rfc/rfc6438.html) similarly describes the goal of balanced paths without reordering a given flow. These are architectural references, not a guarantee that a particular GPU fabric uses those algorithms. Use an exact device/version forwarding and failover contract, then record the observed or proposed paths and rate splits explicitly. Do not divide a single flow among paths unless the actual transport and forwarding mechanism allow that split. This audit cannot discover or optimize ECMP assignments and does not establish that the declared path exists in hardware.

## Prepare bounded scenario files

| Field | Contract |
| --- | --- |
| revision | Short, sanitized identifier for topology, workload and path revision |
| links[] | Unique id; src and dst node IDs; positive integer budget_mbps |
| demands[] | Unique id; src and dst; positive integer required_mbps; same demand set in every scenario |
| scenarios[] | Unique id; unavailable list of link IDs; paths list containing demand ID, positive integer mbps and ordered link IDs |
| normal | Required scenario named normal with an empty unavailable list |

This audit does not decide which failure combinations must be included: a file containing only normal can fit every declared path without any N-1 evidence. Reconcile required scenarios with a separately frozen acceptance matrix before using the report. Unavailable links receive zero effective budget. Declare all affected directions and members when a failure disables an entire physical switch or link. Each positive allocation must traverse a continuous simple directed path from the correct endpoint to the correct destination. Loops, unknown links, repeated demand/path records and malformed input are rejected. Assign multiple paths to one demand only when the split is intentionally declared and feasible under the actual protocol. Every demand must have exactly its required rate allocated, even if this forces a hold in a failure scenario. A path over an unavailable link or a link load above its budget also forces hold.

The input limits are 256 links, 128 demands, 32 scenarios, 512 path records per scenario, 64 links per path and 262,144 JSON bytes. Rates are integer Mbit/s from 1 to 1,000,000,000; this is an arithmetic range, not a supported line rate. Missing or duplicate fields/IDs, invalid paths, and extra fields are rejected. Output contains per-demand admission, per-link offered rate, effective budget, residual headroom and failure reasons. Exit 0 means eligible for review of the declared scenarios, 1 means hold, 2 means invalid input. There is no pass status for hardware.

## Test a two-spine contraction

The downloadable synthetic topology has two independent directed paths from leaf A to leaf B:

```text
               s1
             /    \
          a          b
             \    /
               s2
```

Every directed hop in the fixture has an assumed usable budget of 160,000 Mbit/s (160 Gbit/s). Training requires 130,000 Mbit/s and checkpoint traffic 70,000 Mbit/s simultaneously. In the normal scenario they take separate paths. In the loss-of-spine-1 scenario both move to the second path. These numbers are chosen for arithmetic clarity, not based on equipment testing.

The following values are from the isolated local synthetic fixture run on January 2, 2027. Run the command from the download directory to generate the complete JSON; the table retains its load-bearing fields.

```console
$ python3 fabric-route-capacity-audit.py fabric-route-capacity-fixture.json
```

| Scenario | Directional link | Offered Mbit/s | Budget Mbit/s | Residual Mbit/s |
| --- | --- | ---: | ---: | ---: |
| normal | a-s1 | 130000 | 160000 | 30000 |
| normal | s1-b | 130000 | 160000 | 30000 |
| normal | a-s2 | 70000 | 160000 | 90000 |
| normal | s2-b | 70000 | 160000 | 90000 |
| spine1-out | a-s2 | 200000 | 160000 | -40000 |
| spine1-out | s2-b | 200000 | 160000 | -40000 |

The normal case fits the declared paths; the degraded case holds with exit 1, because both surviving links receive 40 Gbit/s more offered traffic than their budgets. No actual queue drop, NIC bandwidth or failure recovery time has been measured. The local eight-test suite includes 500 deterministic random cases against an independent closed-form two-spine capacity oracle, checks malformed paths, exact equality and missing allocation. It tests the arithmetic and validation, not a real fabric.

## Turn a modeled fit into an acceptance campaign

Before commissioning, capture approved path choices and port/member speeds for both directions and a complete expected demand set. Reconcile paths with actual topology, routing configuration, link aggregation and the applicable vendor support matrix. On the isolated qualification slice, exercise the production-matched workload combination under normal conditions, recording accepted work, offered/achieved rates, per-port transmit and receive bytes on a common timer, error/discard/retry/congestion indicators, and relevant collective latency and job completion tails. Protocol-dependent counters have different accounting boundaries; convert rate from deltas only after confirming unit, wrap/reset handling and elapsed time. Reconcile link identities, direction and counter boundaries rather than adding device rates indiscriminately.

A steady-state model does not cover reconvergence, transient duplication, bursts, shared buffers, adaptive routing, incast, congestion control, head-of-line blocking, loss, reorder, collective dependencies or recovery timing. An accepted budget still needs correctness and performance tests including approved failure scenarios, restoration/N-1 repair, and a safety review of the fault injection procedure. No failure injection on production; use a separately authorized staging environment and a restoration plan. If the model holds, revise the procurement or scheduling contract (capacity, explicitly supportable routing or admission limits) and revalidate against the unchanged required workload. Do not force traffic onto a different path based only on this report. If the isolated test fails, restore the known-good supported topology and collect actual measurements before trying a changed revision. Running or discarding this offline report has no infrastructure side effects.

Use [ECMP hash entropy for GPU fabrics](/writing/ecmp-hash-entropy-gpu-fabrics/) for the distinct forwarding validation problem, [LNet route failure-domain acceptance](/writing/lustre-lnet-route-failure-domain-acceptance/) for storage path qualification, and the [engineering field library](/guides/engineering-field-library/) for wider procurement and acceptance methods.
