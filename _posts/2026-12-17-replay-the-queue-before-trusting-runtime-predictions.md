---
layout: post
title: "Replay the queue before trusting runtime predictions"
seo_title: "Validate HPC Runtime Predictions With Queue Replay"
description: "Wirewalk Analysis explains how to validate HPC job runtime predictions using trace replay, reservation outcomes and a staged rollout."
summary: "Score a runtime predictor by the scheduling decisions it changes and the jobs that wait longer because of those decisions."
date: "2026-12-17T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/replay-the-queue-before-trusting-runtime-predictions/
tags: [HPC, Scheduling, Benchmarking]
---

**Opinion.** Before allowing predicted runtimes to influence HPC dispatch, make the proposed policy replay a busy queue against the operating rules you already use. A predictor can improve average error while a few long jobs it underestimates occupy resources that many short jobs could have used. An operator needs to see those dispatch decisions before changing the queue.

A [preprint by Davide Leone and colleagues](https://arxiv.org/abs/2612.27045), covered in [Wirewalk Signal](/signal/2026-12-14/#research-frontiers-replay-exposes-scheduling-costs-hidden-by-runtime-prediction-error), replays traces from Marconi100 and Fugaku. The authors report that aggregate prediction accuracy and queue outcomes diverged under load. Some predictions reordered competing jobs and increased both average wait and slowdown. In their tests, EASY backfilling was less sensitive than shortest-job-first because the estimate mainly determined which jobs fit in a gap. These results come from trace replay. A site with GPU topology constraints, priority rules and reservations can get different outcomes.

## Measure the decisions that change

Replay the same submission stream with current requested walltimes and with the proposed predictor. Use chronological holdouts so the predictor only sees information available at each submission. Keep job limits, priorities, reservations and node eligibility fixed. Include busy periods, reservations, scarce GPU types and jobs that require a contiguous fabric allocation. Record which jobs start in a different order, which backfill windows they use and how often an estimate would have caused a job to run beyond an expected gap.

<figure class="lab-figure"><img src="/assets/diagrams/replay-the-queue-before-trusting-runtime-predictions.svg" alt="Two node-by-time charts of a four-node queue: on the left a backfilled job is predicted to finish before the top-priority job's reserved start, and on the right it overruns, leaving two nodes idle and starting the top-priority job late." width="960" height="430" loading="lazy" decoding="async"><figcaption><strong>One underestimate, seen as a dispatch decision.</strong> Compare the dashed reserved start in both panels: the highlighted overrun is time the top-priority job waits while two freed nodes sit idle, which no average-error score shows.</figcaption></figure>

Review p95 wait and slowdown by job size and queue alongside utilization. Inspect the worst cases individually. A replay with good averages can hide a small class of multi-node jobs that repeatedly waits longer, or a short-job queue that loses most of the openings it relies on.

## Give predictions a narrow role first

Run the predictor in shadow mode before changing admission. Compare its suggested placements with actual dispatch over a representative period. If replay and shadow results justify a canary, limit it initially to choosing candidates for backfill when the configured top-job reservation can still be protected. Keep the user’s declared time limit and enforcement policy in place. Record both values and fall back to the requested time for job classes without enough history.

For a procurement or rollout decision, ask for dated replay results and a rollback threshold. Choose the threshold from your own reservation and wait-time objectives. If a proposed change saves node-hours while increasing missed reservations or pushing a job class beyond its wait target, the dashboard should make that trade visible before the policy reaches the whole cluster.
