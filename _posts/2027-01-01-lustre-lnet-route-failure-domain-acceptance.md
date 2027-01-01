---
layout: post
title: "Lustre LNet route acceptance: prove both directions before trusting failover"
seo_title: "Lustre LNet Route and Router Failover Acceptance"
description: "Validate forward and return LNet paths, router failure domains, recovery and filesystem correctness with a controlled Lustre acceptance method."
summary: "An acceptance method for routing across separate Lustre LNet networks: record both directions, exercise independent routers, and require workload correctness rather than accepting a locally healthy route."
date: "2027-01-01T16:39:08-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/lustre-lnet-route-failure-domain-acceptance/
tags: [HPC, Lustre, LNet, InfiniBand, Storage networking, Acceptance testing]
content_type: Technical guide
domain: HPC infrastructure
reference_topics: [storage, networking, reliability, benchmarking]
---

A routed Lustre installation can have a convincing inventory of redundant gateways and still have a single effective failure domain. A healthy route on a compute node also does not prove that replies can travel from the storage side. Accept routing as a bidirectional service, with the filesystem in the verification loop, rather than counting gateways.

## Establish the contract

This method targets a controlled Lustre 2.15-series test deployment with LNet dynamic configuration tools. Verify the exact installed package and modules locally (`modinfo lnet`, `modinfo lustre` where applicable), matched project documentation, and supported options with `lnetctl --help` and the route, routing, net, peer and stats subcommands' help. Do not assume health controls or output schemas are interchangeable across patch releases or vendor backports.

Define network names and NIDs exactly as the installed system represents them. For an illustrative topology, compute clients belong to one RDMA LNet network and storage services to another:

| Component | Compute network | Storage network | Physical dependency |
|---|---|---|---|
| Compute test client | `o2ib1` | — | Allocated compute node |
| Router A | `o2ib1` | `o2ib2` | Independently identified switch/power path A |
| Router B | `o2ib1` | `o2ib2` | Independently identified switch/power path B |
| Test Lustre service | — | `o2ib2` | Dedicated test service |

This is an original conceptual topology, not a deployed Wirewalk installation. Real designs may have separate fabrics, more routes, multi-rail peers or asymmetric forwarding. A pair of interfaces on two routers is not independent merely because the NIDs differ.

Write down the allowed route edges in each direction, the gateway NIDs, router pair/failure domains, intended priorities and hop counts, and the client/service peer NIDs. The [Lustre project manual](https://doc.lustre.org/lustre_manual.pdf) describes route inspection, hop counts and route priority (a smaller numeric priority has higher preference). A route marked up is local control-plane evidence, not a delivery measurement. Capture the design's explicit behavior on loss of A, of B and on restoration, including whether the old preferred path should return.

## Inspect before injecting failure

Use administrators' approved read-only inspection on the test client, both routers and the service node. Save host, timestamp, exact version, command, exit status and raw output separately for each role. On routers, inspect both attached networks and routing state. For each endpoint, inspect the local route view toward the other network.

```bash
lnetctl net show -v 3
lnetctl peer show -v 3
lnetctl route show --verbose
lnetctl routing show
lnetctl stats show
lnetctl global show
```

Use these commands only if confirmed by the installed version's help. Record global health and timeout settings but do not change them. On versions that support it, capture an exported configuration (`lnetctl export`) for the operator's restoration plan; protect host addresses/identities and never publish them. Configuration export is not a substitute for verified restoration procedures or a complete snapshot of runtime state.

Compare forward route gateway and destination network with the approved design; repeat from the return endpoint. Confirm each router is actually capable of forwarding between the intended interfaces and its reported state matches the topology. Correlate network state with switch ports, physical topology and maintenance ownership. Counter names and timeout behavior must be interpreted for the exact deployed version; save before-and-after deltas from the same object and avoid subtraction across reset/reboot or peer recreation.

## Test traffic and failover separately

Use a reserved test filesystem, allocated client(s), disposable data, and approved staff controlling the router failure. No fault injection on a production cluster, no route deletion as a casual test, and no modification of shared fabric state from this guide. Do not proceed if the lab cannot isolate the targeted fault or if the recovery owner is absent.

A narrow sequence makes it possible to identify the failure that triggered any symptom.

1. With A and B healthy, validate a short two-way application/workload test using a unique directory, fixed-size deterministic content, a prepared reference checksum manifest and closed files. Include actual data transfer and representative metadata opens/stat operations. If appropriate for the service, arrange an independent reader with an explicit synchronization handoff; a cached read on the writing client is not compelling evidence of transport.
2. With the operator, isolate only A in the approved manner. Track client and storage endpoint route views, routers, application completions, errors and health counters. Maintain a bounded periodic I/O stream (never a retry storm) so the test distinguishes transient interruption from a workload failure.
3. Record maximum observed interruption, invalid or missing results, and the time at which the remaining path delivered correct work. Restore A by the agreed runbook; verify both directions, workload correctness and sustained baseline before moving on.
4. Repeat for B only. Restore B and confirm independent failure-domain recovery. If the architecture includes fabric isolation independent of host faults, stage that as another separately approved test, never combined with the first failure.
5. Follow the operator's rollback if client correctness fails, the time bound is exceeded, or unexpected dependencies are affected. Stop test submissions, preserve logs, restore the original router state via the approved mechanism, and verify baseline route and storage health before cleanup.

A small file with a correct checksum is not a measured scaling result. Use the selected service load and the configured timeout budget of the environment to set separate bounds for control-plane convergence, successful I/O resumption, and investigation of a failed correctness check. Do not invent standard recovery times.

## Check the route evidence manifest

This narrow Python fixture demonstrates a useful evidence gate. Normalize readbacks manually to the controlled manifest; supply one entry per independently observed viable router and direction. This is not a parser for raw Lustre output and does not model LNet selection.

```python
def gate(paths, expected):
    wanted = {(direction, router, domain)
              for direction in ("forward", "return")
              for router, domain in expected.items()}
    actual = set(paths)
    if len(actual) != len(paths) or actual != wanted:
        return "FAIL path evidence"
    if len(set(expected.values())) != len(expected):
        return "FAIL shared failure domain"
    return "PASS route manifest only"

healthy = [("forward", "A", "zone-a"),
           ("return", "A", "zone-a"),
           ("forward", "B", "zone-b"),
           ("return", "B", "zone-b")]
print("both:", gate(healthy, {"A": "zone-a", "B": "zone-b"}))
print("A isolated:", gate(healthy[2:], {"B": "zone-b"}))
print("missing return:", gate(healthy[:-1], {"A": "zone-a", "B": "zone-b"}))
shared = [(d, r, "zone-a") for d, r, _ in healthy]
print("shared domain:", gate(shared, {"A": "zone-a", "B": "zone-a"}))
```

Local execution against the synthetic manifest (no cluster access):

```console
both: PASS route manifest only
A isolated: PASS route manifest only
missing return: FAIL path evidence
shared domain: FAIL shared failure domain
```

This test catches missing reciprocal evidence and a declared shared failure domain. It cannot verify the declared physical domains, measure traffic or establish recovery. Require separate checksum evidence and bounded application outcomes even when the manifest passes.

## Release decision

Accept only when both independent isolation cases complete with the intended alternative path, no unexpected interruption beyond the site-defined budget, intact data and metadata expectations, restored baseline, and no unexplained counters or errors. A route state that recovers without a successful workload is insufficient. If the test cannot exercise both directions, mark the case unverified and record a concrete follow-up rather than declaring redundancy.

### Primary references

- [Lustre manual — Configuring LNet; LNet route and router management; monitoring](https://doc.lustre.org/lustre_manual.pdf).
- [Lustre project manual source — ConfiguringLNet](https://github.com/lustre/lustre-manual/blob/master/ConfiguringLNet.xml).
- [Lustre project LNet Router Configuration Guide](https://wiki.lustre.org/LNet_Router_Config_Guide2).

### Related Wirewalk references

- [Lustre client eviction and recovery evidence](/writing/lustre-client-eviction-recovery-evidence/).
- [Lustre OST headroom and drain planning](/writing/lustre-ost-headroom-drain-planning/).
- [Lustre striping for AI and HPC workloads](/writing/lustre-striping-ai-hpc-workloads/).
- [Wirewalk Reference Library](/library/).
