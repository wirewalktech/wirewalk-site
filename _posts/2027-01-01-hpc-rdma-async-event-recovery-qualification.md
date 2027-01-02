---
layout: post
title: "Separate RDMA asynchronous events from application recovery"
seo_title: "RDMA Async Event Monitoring and Recovery Acceptance for HPC Fabrics"
description: "Use bounded ibv_asyncwatch captures, context-local verbs events and application checks to qualify port recovery without trusting carrier alone."
summary: "Correlate port, completion-queue, queue-pair and workload events without conflating the observer context with a running MPI or AI job."
date: "2027-01-01T18:32:45-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-rdma-async-event-recovery-qualification/
tags: [HPC, RDMA, InfiniBand, RoCE, Verbs, MPI, Reliability, Observability]
content_type: Technical guide
domain: High-speed networking
reference_topics: [networking, parallel-programming, observability, reliability, benchmarking]
---

A port may return to active while the application that depended on it remains unable to progress. Equally, an application's queue pair (QP) can enter an error state while every port still reports active. A useful fabric incident record identifies which object failed, which observation context received the event, and whether the scientific or AI workload completed or recovered correctly.

The source baseline for this procedure is the upstream rdma-core documentation as packaged in Debian trixie version 56.1-1, including [ibv_asyncwatch](https://manpages.debian.org/trixie/ibverbs-utils/ibv_asyncwatch.1.en.html), [ibv_devinfo](https://manpages.debian.org/trixie/ibverbs-utils/ibv_devinfo.1.en.html) and [ibv_get_async_event](https://manpages.debian.org/trixie/libibverbs-dev/ibv_get_async_event.3.en.html). Verify versions on the target: provider behavior and supported failover are platform-dependent. This is a documented procedure and original acceptance framework. No native RDMA adapter or MPI job was executed.

## Identify the event scope

An async event belongs to a particular device context. The libibverbs API returns an event type and an associated union element whose meaning depends on that type. Treat these as different evidence classes:

| Evidence | What to investigate | What not to conclude |
| --- | --- | --- |
| `IBV_EVENT_PORT_ERR` / `IBV_EVENT_PORT_ACTIVE` | Port availability change | Earlier requests all survived |
| `IBV_EVENT_GID_CHANGE` | GID table and path identity | Every established connection has migrated |
| `IBV_EVENT_PKEY_CHANGE` | InfiniBand partition membership | The application can still access the intended peers |
| `IBV_EVENT_QP_FATAL` | QP state and connection lifecycle | A failed optical lane is necessarily the cause |
| `IBV_EVENT_CQ_ERR` | Completion-queue integrity and consumption | Device-wide link failure |
| `IBV_EVENT_DEVICE_FATAL` | Adapter/provider recovery contract | A successful reset is safe for existing jobs |

Here `ibv_asyncwatch` acts as a separate observer. It can help reveal port and device events forwarded to that context, but it is not a universal listener for the QPs and completion queues owned by other processes. Obtain application-context errors through the application's supported diagnostics or instrumentation. A quiet observer, especially one that opened late or exited early, cannot establish that no failures happened.

Similarly, a work completion's error status is separate from an asynchronous context event. Check the application's completion-handling and transport-layer logs rather than trying to map every failed request to an observer message.

## Capture a bounded observation window

Use two staged compute endpoints connected to a test fabric with agreed workload ownership. Capture the adapter and port identifiers, provider userspace build, driver/firmware, link layer and PCI identity. Record the host's clock quality; ideally take timestamps from a common controller as well. Correlate uncertain clocks using intervals instead of assuming exact sequence across nodes.

Choose the actual RDMA device and port after listing available devices. The user-space tool's device name is not the Linux network interface name. The following commands use the documented 56.1-1 options and are non-mutating:

```bash
ibv_devinfo -l
: "${RDMA_DEV:?Set the approved RDMA device}"
: "${RDMA_PORT:?Set the approved RDMA port number}"
ibv_devinfo -d "$RDMA_DEV" -i "$RDMA_PORT" -v
```

On Debian-based hosts, `dpkg-query -W ibverbs-utils libibverbs1` records the installed package releases. On a different distribution, use its package manager and the vendor's provider inventory.

For a one-minute event collection, the following shell wrapper timestamps lines at receipt, does not alter the adapter, and treats a collector timeout differently from a failed start. Run this capture in a dedicated Bash shell without errexit (set -e), so the expected nonzero timeout does not exit before PIPESTATUS is recorded. GNU timeout and stdbuf are required. Store any output in an approved restricted record; this transient capture is not itself a durable event service.

```bash
set -o pipefail
timeout --signal=INT --kill-after=5s 60s \
    stdbuf -oL -eL ibv_asyncwatch -d "$RDMA_DEV" 2>&1 |
    while IFS= read -r line; do
        printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)" "$line"
    done
capture_status=( "${PIPESTATUS[@]}" )
printf 'collector_exit=%s timestamp_loop_exit=%s\n' \
    "${capture_status[0]}" "${capture_status[1]}"
```

An ordinary timeout can produce exit status 124; other failures may mean an inaccessible device, a failed command or an interrupted collector. A status 137 can indicate forced termination and is not an ordinary success. The wrapper does not promise complete line capture if the application does its own buffering or exits abnormally. For acceptance, confirm the collector started before the controlled transition and retains its evidence until after the agreed post-transition dwell. Timestamped lines indicate when userspace received or printed information, not the original hardware event time.

## Distinguish application-context acknowledgement from recovery

If you own a verbs application's event loop, follow the API's acknowledgement convention. The 56.1-1 programmer's manual requires acknowledgment of every successfully retrieved asynchronous event. In particular, object destruction can wait for attached events to be acknowledged so an event cannot outlive the object it refers to. An error-handler path that forgets acknowledgment can complicate teardown and obscure the original fault.

An implementation review should examine:

1. How the event loop receives an event, obtains the relevant object identity while valid and records a minimal diagnostic.
2. How it acknowledges each retrieved event once and avoids queuing raw object pointers for deferred work after their lifetime ends.
3. How error handling stops admission, completes or abandons communication according to the protocol, and notifies the workload supervisor.
4. Whether the recovery mechanism rebuilds the connection where necessary, verifies peer state and resumes only after correctness checks.

Logging must not delay acknowledgment indefinitely. Multiple consumer threads reading the same event queue are not a reliable broadcast mechanism: libibverbs describes delivery to one waiting thread. The application's ownership model should be explicit and separate the event collector's acknowledgement from its transport recovery response.

## Qualify recovery without confusing conditions

The table below is a proposed acceptance matrix, not observed fabric activity. Conduct transitions only on the authorized isolated rig, under the switch/NIC manufacturer's supported test procedure. Never induce adapter fatal events, CQ overruns, or switch outages on a production cluster.

| Case | Test action and expected evidence | Decision gate |
| --- | --- | --- |
| Healthy control | Run the same bounded, valid MPI or collective workload without a link transition. Collect events and workload checks. | Communicated data and workload lifetime satisfy the declared reference. |
| Reserved-link interruption and restoration | Have the test operator apply the approved link interruption; record both endpoints' event windows and path identity before/after. | Independent port readiness returns; workload behavior follows its agreed restart, abort or failover contract. |
| Supported path/membership change | Rehearse an approved change on the isolated fabric, only where the intended transport uses it. | Capture affected membership/path state and prove intended peers are still the ones used. |
| Application error path | Use the library's diagnostic/test path or an application-level controlled fault, not a destructive live-device experiment. | Observe error handling and bounded teardown; acknowledge retrieved events; do not corrupt results. |
| Collector gap | Start too late or stop before the known event in a disposable trial. | Mark incomplete telemetry as unknown; never issue a clean bill of health. |

Before and after each controlled case, compare a known application invariant: for example, checksums of deterministic received data or the reference application result. A completed executable with a mismatched result is not success. Record the timeout or restart policy, actual abort behavior, and what passed on unaffected rails. A framework without supported in-place failover may correctly abort and restart; it must not be judged as transparent recovery unless that was independently proved.

Restore the trial's port and fabric configuration through the approved rollback, verify physical and transport identity, re-run the healthy control, and re-admit only with all required tests passed. If the restore fails, quarantine the affected resource and retain evidence rather than issuing repeated device resets.

Primary references: [rdma-core upstream](https://github.com/linux-rdma/rdma-core), [rdma-core 56.1-1 ibv_asyncwatch](https://manpages.debian.org/trixie/ibverbs-utils/ibv_asyncwatch.1.en.html), [ibv_devinfo](https://manpages.debian.org/trixie/ibverbs-utils/ibv_devinfo.1.en.html), and [ibv_get_async_event](https://manpages.debian.org/trixie/libibverbs-dev/ibv_get_async_event.3.en.html). Reviewed January 1, 2027.

Read next: [mlx5 devlink health recovery evidence](/writing/mlx5-devlink-health-recovery-evidence/), [InfiniBand error-counter deltas](/writing/infiniband-error-counters-deltas-not-totals/), [RoCEv2 GID, VLAN and MTU validation](/writing/rocev2-gid-vlan-mtu-validation/), [RDMA object quota admission](/writing/hpc-rdma-object-quota-admission/).

Related engineering method: [Qualify RDMA completion-channel rearming before accepting event-driven progress](/writing/rdma-cq-notification-rearm-drain-acceptance/).

Related engineering method: [Qualify RDMA connection-manager event ownership before scaling endpoint churn](/writing/rdma-cm-connection-event-ownership-qualification/).
