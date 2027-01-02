---
layout: post
title: Qualify Ceph CRUSH device-class placement against rack failure domains
seo_title: 'Ceph Squid CRUSH: NVMe Device Class and Rack Placement Acceptance'
description: Audit Ceph replicated pool CRUSH rules, class-filtered rack diversity, mapping evidence and degraded-placement headroom before admitting HPC data.
summary: A bounded inventory and mapping gate rejects wrong device classes and shared failure domains even when the replica count is correct; a staging plan tests the actual CRUSH map.
date: "2027-01-02T06:38:36-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ceph-crush-device-class-rack-placement-qualification/
tags: [HPC, Ceph, CRUSH, NVMe, Storage, Failure Domains, Procurement]
content_type: Technical guide
domain: HPC distributed storage placement and recovery
reference_topics: [storage, reliability, architecture-procurement, benchmarking]
---

A mixed-media Ceph installation can provide parallel scientific scratch, machine-learning dataset storage and checkpoint retention on different pools without building a separately operated cluster for every performance class. This flexibility only helps if the desired class and protection policy are both enforceable. A pool labeled fast may have enough NVMe devices in absolute numbers but too few racks containing eligible NVMe OSDs. A replica count of three might offer host isolation without rack isolation. A rack power event could then affect two supposedly independent copies at the same time. The acceptance question is whether the selected replicated rule can place the required number of copies in the intended class and separate failure domains, including a realistic degraded state.

The reference baseline is Ceph Squid, the 19.x release line. Its [CRUSH map documentation](https://docs.ceph.com/en/squid/rados/operations/crush-map/) describes buckets, device classes, shadow trees and placement rules. It states that device classes allow a rule to target particular types of OSDs; classes such as hdd, ssd and nvme are examples, not an independent measurement of a drive. The documentation shows how to create a replicated rule specifying the root, failure domain and optional device class. This guide addresses a conventional replicated rule selecting one OSD per failure domain. Erasure-coded layouts and multi-OSD-per-domain CRUSH MSR rules have different admission questions; do not apply the arithmetic here to them unchanged. The provided local Python model tests a placement gate over a synthetic inventory and supplied mappings. It does not execute CRUSH, contact a Ceph cluster or measure I/O.

## Audit topology before counting drives

CRUSH places objects through pseudo-random mapping against a hierarchical topology and rule; the actual cluster also maintains OSD in/up states and PG mappings. A rack is meaningful only when the recorded rack corresponds to actual shared risk. Check the OSD-to-host connection, enclosure, top-of-rack switches, power, site and intended class versus the system inventory. Drives may share a backend or a network path even if the hierarchy lists different hosts. Record the source and date of the mapping, including any class label overrides. Validate physical identities through the approved hardware inventory rather than drive model guesses.

Ceph's class-specific shadow hierarchies contain only OSDs of the relevant class. They are valuable evidence of the eligible topology for a class-targeted rule. A heterogeneous cluster containing six racks in its ordinary CRUSH tree may expose only two racks in the NVMe shadow hierarchy. With one replica per rack and size=3, three distinct eligible racks are necessary, not three hosts or three devices. A single rack containing 24 suitable OSDs contributes only one rack to that bound.

Consider an operator requiring all three replicas to be placed in different racks during normal operation, and allowing a controlled degraded window after the loss of one rack. The distinction between having enough distinct remaining racks to restore the intended replication and being able to continue some workload under the pool's configured minimum replica threshold is important. Three eligible racks can satisfy the healthy topology bound but leave only two following a rack loss. The [pool documentation](https://docs.ceph.com/en/squid/rados/operations/pools/) separates size from min_size and describes the latter as the minimum number of replicas required for I/O. Do not reduce size or min_size to make a failed procurement gate turn green, and do not claim live availability from domain counting. PG state, network partition, monitor quorum, storage headroom, recovery resources and other failure conditions affect service behavior.

| Question | Evidence |
| --- | --- |
| Which pool and generations are in scope? | Named data pool, configuration revision, effective rule ID, replica and minimum settings |
| Which root and class is selected? | Current rule step dump and class-specific shadow topology |
| Are domain labels real? | Drive serial or approved stable device identity mapped to OSD, host, power/network domain and rack |
| Can the healthy class have enough distinct domains? | Distinct eligible class-domain count and actual map samples |
| Can full protection return after failure? | Remaining class-domain count, usable capacity and tested recovery |
| Are current copies actually in distinct domains? | Live PG up/acting records reconciled against a common inventory epoch |
| Are the workload's accepted results intact? | Application-specific readback, recovery or restart validation |

## Test the acceptance checker against known-answer mappings

A small model exercises four explicit synthetic OSD placements. Four NVMe devices occupy three racks and the HDD device adds a fourth rack not eligible for an NVMe-only rule. The healthy candidate has three distinct NVMe racks. The second candidate places three distinct NVMe OSDs on three hosts but in only two racks. The third candidate places three copies in three racks, but one OSD has the wrong device class. The fourth candidate represents rack C being unavailable and a mapping with only two copies. The gate intentionally holds even if such a degraded mapping might operate under a differently specified recovery contract.

Save as crush_placement_gate.py. The transcript below was produced by running the bounded standard-library fixture. It checks topology eligibility and returned identities; it does not calculate Ceph CRUSH mappings, balance, remapping or availability.

```python
# Explicit synthetic inventory; no CRUSH algorithm or live cluster.
inventory = {
    0: ("nvme", "host-a1", "rack-a"),
    1: ("nvme", "host-a2", "rack-a"),
    2: ("nvme", "host-b1", "rack-b"),
    3: ("nvme", "host-c1", "rack-c"),
    4: ("hdd",  "host-d1", "rack-d"),
}
def check(ids, desired_class, n, failed_rack=None):
    eligible = {i for i,(cl,host,rack) in inventory.items()
                if cl == desired_class and rack != failed_rack}
    racks = {inventory[i][2] for i in eligible}
    issues = []
    if len(racks) < n: issues.append("insufficient_eligible_racks")
    if len(ids) != n or len(set(ids)) != n:
        issues.append("incomplete_or_duplicate")
    if not set(ids) <= eligible:
        issues.append("wrong_class_or_unavailable")
    known = [inventory[i] for i in ids if i in inventory]
    if len({r for _,_,r in known}) != len(ids):
        issues.append("not_distinct_racks")
    return len(racks), issues

cases = [
    ("healthy", [0,2,3], None),
    ("same_rack", [0,1,2], None),
    ("wrong_class", [0,2,4], None),
    ("lost_rack_c", [0,2], "rack-c"),
]
for name, ids, failed in cases:
    domains, issues = check(ids,"nvme",3,failed)
    print(name, "eligible_racks="+str(domains),
          "PASS" if not issues else "HOLD:"+",".join(issues))
    assert (not issues) == (name == "healthy")
```

```console
$ python crush_placement_gate.py
healthy eligible_racks=3 PASS
same_rack eligible_racks=3 HOLD:not_distinct_racks
wrong_class eligible_racks=3 HOLD:wrong_class_or_unavailable
lost_rack_c eligible_racks=2 HOLD:insufficient_eligible_racks,incomplete_or_duplicate
```

The model exposes two distinct acceptance failures that a replica-count-only test cannot see. Eligibility after failure is a necessary combinatorial bound; it does not guarantee that the actual weighted CRUSH map will find valid mappings, nor that a sufficiently full cluster can complete placement. The fixture's data does not include capacity or runtime state. Use a separate per-domain allocation and recovery budget for those.

## Capture and test the actual map without changing placement

On an owner-approved isolated Squid test environment, collect the exact Ceph and CLI version, identify the designated replicated test pool, confirm monitor and OSD health and obtain snapshots of the relevant read-only commands. The [Squid monitor command API](https://docs.ceph.com/en/squid/api/mon_command_api/) documents the monitor interfaces, and the [OSD and PG monitoring documentation](https://docs.ceph.com/en/squid/rados/operations/monitoring-osd-pg/) describes how to observe their state. Use a read-only Ceph identity where the command permissions allow, and restrict output files to the operator's private workspace. Even a map of device names and physical topology may be sensitive. Do not upload it to a public fixture.

With a correct Ceph configuration and an approved test pool name, the following are proposed read-only inventory commands. They have not been run against a Ceph deployment for this article.

```bash
ceph --version
ceph status
ceph osd pool ls detail
ceph osd pool get "$TEST_POOL" crush_rule
ceph osd pool get "$TEST_POOL" size
ceph osd pool get "$TEST_POOL" min_size
ceph osd crush rule dump
ceph osd crush tree --show-shadow
ceph osd tree
ceph osd getcrushmap -o ./capture.crush
```

Keep the rule dump, class tree and binary map from the same stable configuration where possible; changes concurrent with collection invalidate an apparent contradiction. Re-read the rule and map before accepting. An exported CRUSH map is a snapshot of placement policy, not the complete live OSDMap. Keep the actual up/in status, PG maps and any remaps separate. The [crushtool Squid manual](https://docs.ceph.com/en/squid/man/8/crushtool/) specifies an offline test using an input map and a range of synthetic values, with replica-size and mapping output. With the matching supported tool installed in the local test environment, use the exported binary map:

```bash
crushtool -i ./capture.crush --test \
  --min-x 0 --max-x 1023 --num-rep 3 \
  --show-statistics --show-bad-mappings --show-mappings \
  > ./capture-mapping-test.txt
```

The number 3 and input range are a proposed synthetic test, not the discovered size or PG count. Substitute the actual required replicated size, ensure the candidate map is readable, and separate the numeric rule of interest in the output. The command may test other rules as well; a success for the wrong rule does not qualify the pool. Compare each tested mapping's OSD IDs against the captured class and physical rack inventory, and check for short mappings and duplicate domains. Examine any invalid or incomplete map result instead of averaging it away. An apparently good distribution across devices cannot establish equivalent performance or a service-level availability target. A sample of 1024 input values is a finite check; widen coverage as required and separately compare current real PG mappings. It is not the exact set of live PG placements, because the OSD map, upmap choices, pool mapping, current availability and other state can differ.

## Plan degraded-mode and workload qualification

Create a copy of the candidate hierarchy in a separate disposable test cluster with the intended class mix, root and rack boundaries. The map author should specify the desired failure condition and independently verify that removing one class-specific rack from eligibility cannot be silently satisfied by another class. First check the offline topology and map under each named rack-loss scenario. Then conduct actual failure/recovery tests only through an approved maintenance and staging plan; no production OSD-out, rule reassignment, map import or cluster reweight is prescribed here. A staged operation should have a defined timeout, rollback and escalation when PGs or application I/O stall. Record affected domains, initial and final PG states, decommissioned and replacement capacity, data recovery progress and application readback correctness.

A useful acceptance pair is a planned immutable scientific dataset readback and a fixed checkpoint/restart workflow. Test healthy and degraded states with the identical logical data, object/stripe settings, client software, batch concurrency and target protection rule. Distinguish outstanding I/O, acknowledged completed I/O, validated output and retries. Check capacity headroom in eligible domains; plenty of HDD space does not fix an NVMe-limited pool. Consider recovery network and disk traffic and test tail completion time and restart time separately from sustained average throughput. Do not characterize a live production event from the synthetic fixture above.

Changing a replicated pool rule can cause data movement; retaining an original map does not make rollback instantaneous or risk-free. Under a separately approved staged change, keep the previously accepted rule and pool configuration, ensure sufficient headroom for reversal and document the shutdown or restore procedure. If unexpected remapping, performance degradation or loss of domain diversity occurs, stop further rollout; have the owner decide how to restore the configuration and wait for the agreed verified healthy state. Do not restore arbitrary historical maps to a changing cluster. The safe rollback for this guide's read-only capture and offline audit is simply to retire the local candidate files.

Procurement should finally require both the desired class-specific map and the degraded-state domain and capacity contract. An NVMe-only pool with enough devices but insufficient racks can be perfectly usable for an application that accepts lower resilience; it is not a valid substitute for an explicitly rack-resilient checkpoint design. Establish this distinction contractually before comparing dollars per terabyte.

## References and related work

- Ceph Squid: [CRUSH maps](https://docs.ceph.com/en/squid/rados/operations/crush-map/), [pools](https://docs.ceph.com/en/squid/rados/operations/pools/), [crushtool](https://docs.ceph.com/en/squid/man/8/crushtool/), [monitor command API](https://docs.ceph.com/en/squid/api/mon_command_api/) and [OSD and PG monitoring](https://docs.ceph.com/en/squid/rados/operations/monitoring-osd-pg/).
- [Ceph erasure-coded data pool acceptance](/writing/ceph-erasure-coded-data-pool-acceptance/) and [HPC capacity by failure domain](/writing/size-hpc-capacity-by-failure-domain/) provide complementary protection and capacity reasoning.
