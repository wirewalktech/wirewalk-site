---
layout: post
title: "Measure the payload gap in optical fabrics"
seo_title: "Optical AI Fabrics: Measure Payload Interruptions Under Load"
description: "Wirewalk Analysis proposes an acceptance test for reconfigurable optical AI fabrics that measures useful-payload interruption and token and training-step tails."
summary: "Qualify optical path changes with live payload, packet fallback and workload tail latency."
date: "2026-12-08T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/measure-the-payload-gap-in-optical-fabrics/
tags: [HPC, Networking, Optical Fabrics, Benchmarking]
---

**Opinion.** Buy a reconfigurable optical fabric against a useful-payload interruption budget. A switch can report that it changed paths while the receiver, protocol or application still waits for usable data. Measure that interval under the workloads the fabric is meant to carry.

## Set the budget by workload phase

A [December optical interconnect preprint](https://arxiv.org/abs/2612.10301), covered in [Research Frontiers](/signal/2026-12-07/#research-frontiers-optical-fabric-study-measures-reconfiguration-budgets-by-moe-phase), estimates how much reconfiguration interruption different mixture-of-experts workloads could absorb. At 400 Gb/s effective payload per direction and a 90% useful duty target, its trace-based model estimates median budgets of 38–139 ns for decode and 23–221 µs for prefill and training across the evaluated states. These are calculated limits for those traffic states. A procurement test has to measure the fabric, endpoints and software as delivered.

## Put live traffic on both sides of the change

For each path change, record the command, last valid application payload on the old path and first valid payload on the new path. Report command-to-payload and the interruption at the application boundary. Instrument receiver readiness, retries and the packet fallback so a quick path acknowledgment cannot mask stalled or dropped transfers. Include changes in both directions, simultaneous changes and one degraded link. Check the p99 gap and the worst observed interruption alongside median recovery.

<figure class="lab-figure"><img src="/assets/diagrams/measure-the-payload-gap-in-optical-fabrics.svg" alt="Timeline of one optical path change showing the switch acknowledgment arriving well before the first valid payload on the new path." width="960" height="430" loading="lazy" decoding="async"><figcaption><strong>One path change, seen from the application.</strong> The gray bracket is what a switch acknowledgment covers; the accent bracket, from last valid payload to first valid payload, is the interval to hold against the phase budget.</figcaption></figure>

Run the same model, batch mix, expert placement and offered load with static paths, reconfigurable paths and packet fallback. For serving, compare first-token and inter-token latency and SLO-compliant tokens per second under decode bursts and prefill interference. For training, compare step tails and useful throughput over repeated changes. Hold topology and scheduler policy fixed across runs, then retest under competing jobs.

## Make the fabric earn each switch

Give the operator a policy for deferring changes that would overrun the phase budget. If a fabric can meet that budget between steps or at longer transfer boundaries, qualify it for those windows. Require packet fallback to stay within the workload SLO during transitions and faults. This turns a switch specification into an acceptance criterion that operations can monitor after delivery.
