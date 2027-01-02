---
layout: post
title: Qualify missed timer expirations before trusting HPC telemetry intervals
seo_title: 'Linux timerfd: HPC Sampler Expiration and Epoch Qualification'
description: Validate native monotonic timerfd expiration counting and preserve missing sampling intervals before interpreting HPC telemetry and control-loop evidence.
summary: A bounded native Linux fixture uses an overdue absolute timer to distinguish one descriptor read from many expirations before proposing target observability acceptance.
date: "2027-01-02T05:38:44-05:00"
category: HPC Operations
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-timerfd-sampler-expiration-accounting-qualification/
tags: [HPC, Linux, timerfd, Observability, Telemetry, Benchmarking]
content_type: Technical guide
domain: Node-local observability and sampling evidence
reference_topics: [os-kernel, observability, benchmarking, reliability]
---

A cluster-local telemetry agent may periodically sample GPU utilization, storage progress, or power and temperature counters. An overloaded node can delay the sampler itself precisely when the workload behavior is most interesting. If the collector labels each completed read as one elapsed polling interval, the resulting chart may make a resource stall look shorter than it was. If the collector inserts repeated copies of the latest value for every missed sample, it creates measurements that no sensor produced. Observability systems used for HPC acceptance need to admit the sampling path before using the resulting time series to compare candidates.

A Linux timer descriptor is useful for integrating periodic sampling with a file-descriptor event loop. According to [timerfd_create(2), Linux man-pages](https://man7.org/linux/man-pages/man2/timerfd_create.2.html), a timerfd can be set with relative or absolute initial expiration and an optional interval. After one or more expirations, a successful read of the descriptor returns an eight-byte unsigned 64-bit integer in host byte order containing the number of expirations since the last successful read or timer reconfiguration. A nonblocking read with none available fails with EAGAIN. Readiness therefore means an expiration count can be read; a single readiness event or read need not represent a single scheduled sample.

The proposed method uses CLOCK_MONOTONIC to establish elapsed scheduling intervals within a single boot and observation context. Do not treat a monotonic timestamp as a cross-machine wall-clock timestamp. Timerfd also supports other clock choices documented in the manual. CLOCK_BOOTTIME includes time spent suspended, unlike CLOCK_MONOTONIC. Wall-clock based scheduling can encounter discontinuous clock steps, and the manual explains special cancel-on-set behavior for certain absolute real-time timers. Select a clock appropriate to the question and log it. Avoid changing the system clock to test this collector.

## Keep scheduled intervals separate from sensor observations

When a periodic timer is serviced late, the expiration count tells the collector how many timer expirations occurred, not what values the sensor had at each deadline. Define the nominal schedule from the initial deadline and configured period in the timer's own clock domain. When the sampler consumes count n, the sequence can advance by n nominal positions; it still has at most the actual sensor observations it succeeded in collecting. Keep the intended deadlines, actual sensor read start and end timestamps, resulting values or explicit errors, and the evidence status of every gap.

A conceptual control for a sampler that receives one descriptor notification after several intervals is:

```text
nominal deadlines:   1      2      3      4      5
timer notification:                         [count=4]
sensor acquisition:                          [actual read]
stored observations: gap    gap    gap    one actual observation
```

The diagram describes a model rather than a measured delay. The observation should be labeled with its actual acquisition time or documented measurement interval, not automatically stamped at deadline 4. The acquisition itself can take enough time for another nominal expiration to occur. When the sampler returns to the event loop, it must handle that new count independently. If a hardware provider exposes its own continuously integrated energy counter, a valid delta may cover an entire elapsed interval, but it still does not reconstruct the instantaneous values of missing samples.

Specify whether the collector takes one observation, marks all missed scheduled positions unknown, or deliberately stops the measurement when the gap exceeds an acceptance threshold. An attempt to call the sensor n times as fast as possible is generally a burst of present-time observations, not a recovery of history. Some sensor interfaces provide historical buffered samples with their own timestamps and sequence numbers. In that case, count actual provider records and reconcile the provider's clock/domain rather than substituting timer expirations for them.

Track both the timer sequence and a separate configuration generation. A timer can be rearmed, disarmed and repurposed; the pending expiration accounting begins again when the timer settings are modified. If a new period or clock is selected, close the old measurement epoch with whatever evidence is available and start a new one. Do not join counts over a rearm and pretend the intervals were identical. If a collector restarts, associates a different file descriptor or changes measurement target, retain this boundary too. Descriptor numbers can be reused; a descriptor integer is not a permanent collector or workload ID.

## Execute a small native overdue-deadline control

This C fixture creates a nonblocking monotonic timerfd with close-on-exec and checks that its initial disarmed state produces EAGAIN. It then sets the first absolute expiration one second in the past, with the recurring period set to 100 milliseconds. The successful read must report multiple expirations, at least ten under the stated test timing. It closes with an explicit disarm and verifies that no previously counted event survives as another ready read.

The past deadline deliberately creates the overdue condition without sleeping, stressing services, changing clocks or needing a privileged scheduler configuration. The fixture uses one local descriptor and makes no network calls. It requires Linux timerfd support, a monotonic time since boot of at least two seconds, and the Linux C library headers. Save as timerfd.c. The assertion concerns the lower bound, not a specific observed count or timer precision. This exact native program executed on Linux 6.18.64 using GCC 14.2.

```c
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/timerfd.h>
#include <time.h>
#include <unistd.h>

int main(void) {
    int fd = timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC);
    assert(fd >= 0);
    uint64_t count = 0;
    assert(read(fd, &count, sizeof count) == -1 && errno == EAGAIN);
    puts("disarmed nonblocking timer: EAGAIN");
    struct timespec now;
    assert(clock_gettime(CLOCK_MONOTONIC, &now) == 0);
    assert(now.tv_sec >= 2);
    struct itimerspec timer = {
        .it_value = {now.tv_sec - 1, now.tv_nsec},
        .it_interval = {0, 100000000L}
    };
    assert(timerfd_settime(fd, TFD_TIMER_ABSTIME, &timer, NULL) == 0);
    assert(read(fd, &count, sizeof count) == sizeof count);
    assert(count >= 10);
    puts("past absolute periodic deadline: at least ten expirations in one read");
    struct itimerspec disarmed = {0};
    assert(timerfd_settime(fd, 0, &disarmed, NULL) == 0);
    assert(read(fd, &count, sizeof count) == -1 && errno == EAGAIN);
    puts("explicit disarm: EAGAIN; prior epoch count not carried");
    assert(close(fd) == 0);
    puts("native timer protocol: PASS");
}
```

```console
$ uname -r
6.18.64
$ cc --version | head -1
cc (Debian 14.2.0-19) 14.2.0
$ cc -std=c11 -Wall -Wextra -Werror -O2 timerfd.c -o timerfd
$ ./timerfd
disarmed nonblocking timer: EAGAIN
past absolute periodic deadline: at least ten expirations in one read
explicit disarm: EAGAIN; prior epoch count not carried
native timer protocol: PASS
```

The local fixture validates the distinction between one read and multiple elapsed expirations. The bound was satisfied; the actual count is intentionally not presented as a deterministic scheduling-latency measurement. The rearm and disarm semantics were tested locally on the specified kernel; no physical BMC, accelerator, storage or fleet monitoring pipeline was exercised. This is a protocol known-answer test, not a claim about sampling rates that a target cluster can sustain.

The read contract requires that the destination buffer can store the full eight-byte integer. The code verifies the return length and checks EAGAIN only after verifying read failure. A real event loop should handle interruptions, unusual errors and descriptor shutdown explicitly instead of retrying forever. Establish one consumer for the timer count. If two threads or processes read the same timer descriptor, the counts may be consumed by whichever reader wins and cannot simply be added to each independent sampler's expected sequence. Bound the number of descriptors and ensure each descriptor is closed on all failure paths; close-on-exec helps avoid unintentionally extending descriptor ownership when launching workload helpers.

## Plan a representative sampling acceptance test

Start with an isolated job reservation or single lab node. Use the intended image, installed kernel, runtime/event-loop library, telemetry provider and collector implementation. Preserve the current sampler configuration rather than changing monitoring on a production cluster. Choose a small deterministic workload with an independently known progress sequence. Set an approved finite experiment duration and sensor rate that stays within provider documentation and target quotas. Never issue a high-rate hardware-management polling workload on shared devices merely to demonstrate overload.

Record the initial timer deadline and period, clock source, boot/measurement identity, expected sensor identity, actual sensor timestamps and errors. Mark start and end of each sample acquisition, including time elapsed waiting on provider queries rather than merely the time a polling callback was posted. Preserve the integer expiration count for every successful timer read. If multiple sensors share a periodic loop, also record which sensors returned and which missed their individual measurement gates. Otherwise a slow provider can delay unrelated series without the reader being able to distinguish them.

In the actual approved target allocation, a read-only environmental baseline may include:

```bash
uname -r
cat /proc/self/limits
cat /proc/self/cgroup
```

These commands are proposed inspection steps, not target execution evidence. Check resource constraints for the actual collector process and deployment context. A login-shell limit or a benchmark running outside the monitored workload's allocation may not represent the service. If the collector crosses containers or hosts, record each clock domain and approved timestamp alignment evidence; absolute monotonic values from different kernels do not become comparable merely by sharing the same unit.

Use a sequence of separate controls with their own start/stop epoch:

- **Healthy sampling:** run the same bounded workload without induced delays. Every accepted sample must have an actual sensor observation and a valid measurement time. Confirm the reported scheduled count, successful count, errors and gap accounting reconcile within each epoch. Determine normal collection overhead from the actual target observations, not this small fixture.
- **Delayed reader:** in the isolated collector fixture deliberately pause only the event-loop consumer for several nominal intervals while leaving the timer armed. After release, capture the count and actual sensor acquisition. Confirm the output admits no fabricated historical values; check that the marked gap appears in both the machine-readable data and reader-facing charts.
- **Provider slowdown:** configure the test sensor stub to return slowly or emit a clear timeout. Record whether pending timer expirations accumulated during the query. Confirm the actual provider error and scheduled gap remain separate.
- **Reconfiguration:** in staging only, make an approved period change and record the disarm/rearm boundary. Confirm that old pending expectations are closed explicitly, and that the first new observation belongs to the new epoch. If the collector restarts, verify that its previous state cannot be misread as continuous.
- **Termination and export:** stop only the test instance and confirm that pending or missing sensor records are not backfilled as a last successful measurement. Exercise the data export and visualization using the identical saved records, then compare with independent reconstruction of the interval ledger.

Set numeric gates from the instrument's purpose and demonstrated target data. For example, reject a candidate when excessive gaps would hide the event under investigation even if its mean utilization is plausible. In an energy study, separately verify source meter semantics, counter wraps/resets and elapsed boundaries before comparing energy per valid result. A sampler callback count alone is neither a workload count nor a valid denominator. If the study uses only endpoints of a proper cumulative counter, preserve the full endpoint interval and do not turn the delta into invented intermediate samples.

## Operational acceptance and rollback

Require a complete epoch ledger with no invented observations, explicit gap counts, actual sensor errors, exact device identity, and monotonic observation bounds. Compare accepted work and coverage jointly with monitoring overhead. There may be a tradeoff between high collection rate and workload perturbation; if a high rate loses evidence or disturbs the intended job, a measured slower configuration with sufficient coverage is preferable. If the benchmark depends on transient effects shorter than any feasible measurement interval, choose a different measurement mechanism whose capabilities have been qualified. Do not extrapolate precision from the timer API alone.

If acceptance fails, stop the isolated sampler, close its descriptors and preserve logs, restore the previously approved sampling configuration and rerun the healthy baseline. Reconcile data explicitly instead of overwriting a gap with a later value. Never adjust production system time, interrupt an existing telemetry daemon or change unrelated kernel settings as a troubleshooting shortcut.

The [eventfd generation-completion qualification](/writing/hpc-eventfd-completion-generation-qualification/) treats a different notification mechanism whose counts likewise require application identity. The [PTP clock uncertainty fabric qualification](/writing/ptp-clock-uncertainty-fabric-latency/) provides a separate basis for determining whether observations across hosts can be aligned. Use those distinctions before expanding a local timer design into cluster-wide performance evidence.
