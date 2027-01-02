---
layout: post
title: "Reconcile checkpoint discovery after missed filesystem notifications"
seo_title: "HPC Checkpoint Discovery: inotify Overflow and Namespace Reconciliation"
description: "Treat inotify notices as discovery hints, validate immutable manifests independently and test reconciliation when queue overflow or remote publication hides events."
summary: "An executed local Linux inotify fixture verifies rename visibility and an explicitly simulated lost-event recovery, without claiming distributed filesystem notification support."
date: "2027-01-01T22:36:16-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-checkpoint-inotify-reconciliation-qualification/
tags: [HPC, Checkpoints, Linux, Storage, inotify, Recovery, Reliability]
content_type: Technical guide
domain: HPC storage and recovery
reference_topics: [storage, os-kernel, reliability, observability]
---

A workflow coordinator may watch a staging directory for a newly completed simulation checkpoint to decide whether a recovery test can begin. The temptation is to use a notification as the authoritative publication record and advance the workflow whenever an event arrives. That assumption breaks when the watcher starts after publication, restarts during handoff, observes a queue overflow or misses a change originating at a different storage client. A successful notification says something about an observed local filesystem operation; it says little about the correctness of the complete checkpoint graph.

The Linux [inotify(7) manual](https://manpages.debian.org/trixie/manpages/inotify.7.en.html) and [inotify_init1(2)](https://manpages.debian.org/trixie/manpages-dev/inotify_init1.2.en.html), from Debian trixie man-pages 6.9.1-1, document the watch descriptor, masks, event stream and limitations. The local Python fixture below actually created a watch on a temporary directory, observed one local rename-to event and performed a synthetic missed-event reconciliation. It did not saturate a kernel queue, simulate a distributed filesystem, prove a checkpoint's durability or perform a scientific restart. The target deployment's kernel and filesystem types must be checked separately.

## Define the authoritative generation record

Keep the publication protocol separate from the discovery protocol. Publish a manifest only when the producer has finished and verified the required parts, and use an approved immutable generation-identity contract. A stable name may indicate publication under that contract, but a consumer still validates the manifest’s generation, expected part count, actual identities, lengths, hashes or other integrity policy, format and compatibility with the selected restart image. An event does not validate any of those fields. A local rename is not a general durability guarantee. Confirm a filesystem-specific durability contract independently before using a checkpoint as the authoritative recovery point.

An observer should reconcile published generations at startup from the actual namespace. Doing this only once is not enough: a rename can occur during enumeration or while a watcher is installed or recreated. Use an idempotent reconciliation path keyed by stable generation identity rather than counting newly arrived notices. Keep a periodic bounded rescan so lack of notices does not forever suppress a generation. If the application replaces a watch or receives IN_IGNORED, IN_DELETE_SELF or relevant watch-invalidating events, treat the cached directory state as uncertain and reconstruct it against the authorized path and expected parent. Reject a replacement path that fails the namespace or ownership policy rather than silently watching the wrong directory.

The event stream includes a watch descriptor, mask, cookie and optional name. For a same-directory atomic rename, IN_MOVED_TO indicates arrival at the destination; IN_MOVED_FROM and IN_MOVED_TO can be related by a cookie when available. The documented matching is not guaranteed to be an uninterrupted atomic pair in the received event stream; one corresponding event may not be available in the watched scope. Identical successive unread event records can be coalesced. Therefore an event count must not be used as a checkpoint byte or generation count.

| Observation | Correct interpretation | Required next step |
| --- | --- | --- |
| Existing generation when watcher starts | May not generate any new event | Enumerate and validate eligible manifest independently |
| Rename into watched directory | Local event hint that a destination arrived | Resolve name inside approved directory; validate identity and manifest |
| Duplicate notice or rescan finding | Repeated discovery of possible same generation | Check durable idempotency/restart ledger |
| IN_Q_OVERFLOW | Event continuity uncertain; watch descriptor is -1 for overflow | Reconcile actual state; rebuild watcher state as required |
| No notification across remote clients | Not evidence of no new checkpoint | Poll authoritative storage view with declared bounds |

The manual specifically notes that inotify does not catch remote events on network filesystems and suggests falling back to polling to catch such changes. Some distributed storage software may implement related mechanisms with different contracts, but do not infer notifications for remote publication merely because a local watch succeeded on that filesystem. When choosing a design, use polling or the filesystem/vendor's documented event system and qualify its own consistency and replay behavior. Individual directory watches are not recursive. A nested hierarchy can require multiple watches and careful namespace updates; a bounded single manifest namespace is preferable to indiscriminate recursive monitoring of every checkpoint part.

## Execute an isolated local arrival-and-reconciliation test

The following Linux-only Python fixture obtains an inotify descriptor via libc and subscribes to MOVED_TO on a private temporary directory. It prepares a pre-existing name, scans that directory, and then performs a rename within it. The parser checks the event mask and filename rather than counting raw read buffers. Afterward it explicitly simulates a lost event by injecting an overflow record into the fixture's control flow and scanning again. No kernel resource limits are changed, no large event flood is generated and no shared directory is accessed. The fixture's oracle consists only of regular file names ending in .ready. Actual applications need manifest validation, not the toy suffix predicate.

Save as inotify_discovery.py:

```python
import ctypes, os, struct, select, tempfile
from pathlib import Path

MOVED_TO = 0x00000080
Q_OVERFLOW = 0x00004000
libc = ctypes.CDLL(None, use_errno=True)
libc.inotify_init1.argtypes = [ctypes.c_int]
libc.inotify_init1.restype = ctypes.c_int
libc.inotify_add_watch.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_uint32]
libc.inotify_add_watch.restype = ctypes.c_int
HEADER = struct.Struct("=iIII")
def scan(root):
    # A tiny complete-name oracle; real code must validate manifests.
    return {p.name for p in root.glob("*.ready") if p.is_file()}
def read_events(fd):
    data = os.read(fd, 4096)
    i = 0
    events = []
    while i < len(data):
        wd, mask, cookie, n = HEADER.unpack_from(data, i)
        i += HEADER.size
        assert i + n <= len(data)
        name = data[i:i+n].split(b"\0", 1)[0].decode()
        i += n
        events.append((wd, mask, name))
    return events
with tempfile.TemporaryDirectory(prefix="wirewalk-watch-") as d:
    root = Path(d)
    (root / "before.ready").write_text("fixture\n")
    fd = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    if fd < 0:
        raise OSError(ctypes.get_errno(), "inotify_init1")
    try:
        wd = libc.inotify_add_watch(fd, os.fsencode(root), MOVED_TO)
        if wd < 0:
            raise OSError(ctypes.get_errno(), "inotify_add_watch")
        initial = scan(root)
        assert initial == {"before.ready"}
        print("initial reconciliation: before.ready")
        (root / "second.tmp").write_text("fixture\n")
        os.rename(root / "second.tmp", root / "second.ready")
        readable, _, _ = select.select([fd], [], [], 2)
        assert readable
        live = read_events(fd)
        assert any(w == wd and m & MOVED_TO and n == "second.ready"
                   for w, m, n in live)
        print("native local watch: second.ready MOVED_TO")
        # Explicitly simulate a lost event. Do not reproduce kernel overload.
        known = initial | {"second.ready"}
        (root / "unseen.ready").write_text("fixture\n")
        synthetic = [(-1, Q_OVERFLOW, "")]
        if any(mask & Q_OVERFLOW for _, mask, _ in synthetic):
            known = scan(root)
        assert known == {"before.ready", "second.ready", "unseen.ready"}
        print("synthetic overflow recovery: all 3 names reconciled")
    finally:
        os.close(fd)
```

Actual local execution January 1, 2027 on Python 3.12.16, Linux 6.18.64:

```console
$ python --version; python inotify_discovery.py
Python 3.12.16
initial reconciliation: before.ready
native local watch: second.ready MOVED_TO
synthetic overflow recovery: all 3 names reconciled
```

The first name exists before watching begins and is recovered via the initial scan. The second arrival is confirmed with a native inotify event. The third is introduced outside the local watched event type and the loss condition is explicitly synthetic. The test verifies that reconciliation adds the overlooked name rather than marking discovery complete based on the event ledger. This does not reproduce actual kernel queue overflow or lost remote-client events. A real controller must handle races between enumeration and delayed publication, directory replacement, parse errors, interrupted scans and permissions failures. Implement explicit bounded retries, maintain uncertainty flags until reconciliation has a supported basis, and retain observed generation IDs for deduplication.

## Stage the discovery protocol with a real workload shape

On an approved isolated shared storage mount, create a temporary test hierarchy with no production checkpoint path, no scheduler restart hooks and no automated job cancellation. Verify the intended writer and observer mount identities and their authorized visibility before the experiment. Keep initial objects small, use unique test-generation IDs, and preserve manifest and part hashes. Test one writer and one observer on the same node first, recording application-level events and independent namespace reconciliation results. Capture version, mount/path type, watch masks, local time observations and allowed polling cadence.

Next place the writer on a different reserved client while the observer remains on the first. Using an approved staging workflow, publish small verified manifests and observe whether the local observer actually receives any notice. Confirm publication via independent polling or the storage product’s documented readback procedure. If no notification arrives, do not diagnose a remote-link outage from that result; inotify's remote-change limitation is already documented. If a notification arrives on a specific environment, that single observation does not establish persistence, replay or universal support. Record the exact version and topology and test watcher restart and recovery explicitly.

Qualify the polling-only baseline and event-plus-reconciliation candidate with identical generation sets and timing requirements. Count expected publications once, confirmed valid manifests once, unobserved or invalid manifests, duplicate discovery attempts, time to initial discovery and time to accepted recovery decision. Keep generation production times distinct from observer timestamps. If different hosts' wall clocks are used, document synchronization uncertainty or avoid cross-host subtraction; measure per-process durations with local monotonic clocks. An improved discovery delay only matters when the restart eligibility check remains correct. A missed object or prematurely accepted generation is a failure even if the median event delay was reduced.

Simulate missed observations inside the application’s staging test harness, not by changing the kernel's per-user watch limits or overwhelming a shared host. Include a watcher started after publication, one paused while a generation is added, one restarted with pending work and one receiving a synthetic overflow signal. Ensure the restart candidate set is rebuilt from the authorized namespace and converges to the valid generation set in each scenario. For actual production overflow handling, the kernel event means dropped events occurred; a rescan must be bounded and keep policy in hold until reconciliation permits admission. Treat a failed scan as failed visibility, not an empty dataset. Repeat scans or use a publication epoch protocol to handle concurrent publication according to the application contract. This decision boundary should be tested with invalid/incomplete manifests, duplicate generation payloads and modified parts as well as valid ones.

When namespace reconciliation completes, verify the actual checkpoint restart eligibility through the application-specific test; accepted manifests are not a substitute for validating reconstructed solver or training state. If event-driven discovery is unreliable, disable this optional optimization in the test controller and restore the polling-only baseline. Shut down the observer cleanly, close its watch descriptors, retain logs and cleanup only files generated in the private staging directory. A production restart should not be triggered by this fixture. A correct discovery service supports recovery evidence; it does not define crash durability or prove recovery performance on its own.

Related: [checkpoint single-winner publication](/writing/hpc-checkpoint-noreplace-publication-race/), [node-local scratch result publication](/writing/slurm-node-local-scratch-staging-result-publication/), and [distributed AI checkpoint restart testing](/writing/distributed-ai-checkpoint-storage-restart-testing/).
