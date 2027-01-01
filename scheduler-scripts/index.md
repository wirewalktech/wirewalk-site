---
layout: resource
title: HPC scheduler script libraries
seo_title: "681 HPC scheduler scripts for Slurm, PBS, LSF"
description: "681 single-purpose scheduler scripts for Slurm, PBS, LSF: submission rules, routing, prologs, epilogs and health checks, each with source, settings and install steps."
permalink: /scheduler-scripts/
parent_url: /guides/
parent_title: Problem guides
nav_section: guides
eyebrow: Ready-to-adapt policy scripts
summary: "681 single-purpose scheduler scripts for Slurm, PBS, LSF: submission rules, routing, prologs, epilogs and health checks, each with source, settings and install steps."
---
Most scheduler policy is a handful of small rules: require a time limit, keep CPU jobs off GPU nodes, clean up scratch, drain a node with a bad DIMM. These libraries collect those rules as short, single-purpose scripts you can read, adapt and install one at a time.

<div class="resource-grid">
<section class="resource-card"><h2><a href="/slurm-lua/">Slurm Lua script library</a></h2><p>job_submit.lua and cli_filter.lua rules, jobcomp and burst buffer scripts, prologs, epilogs, health checks and admin tools, all in Lua.</p><p class="small muted">475 scripts</p></section>
<section class="resource-card"><h2><a href="/pbs-hooks/">PBS hook script library</a></h2><p>Python hooks for OpenPBS and PBS Professional: queuejob and modifyjob checks, routing, execjob prologue and epilogue, periodic node checks.</p><p class="small muted">118 scripts</p></section>
<section class="resource-card"><h2><a href="/lsf-scripts/">LSF esub and elim script library</a></h2><p>esub submission checks, elim load indices, pre- and post-execution scripts and job starters for IBM Spectrum LSF.</p><p class="small muted">88 scripts</p></section>
</div>

## Where the same rule lives in each scheduler

| What you want to do | Slurm | PBS | LSF |
|---|---|---|---|
| Check or rewrite a submission | `job_submit.lua` (in slurmctld) | `queuejob` hook (in the server) | `esub` (on the submission host) |
| Check a change to a queued job | `slurm_job_modify()` in `job_submit.lua` | `modifyjob` hook | `esub` (bmod) |
| Run something on the node before the job | `Prolog` | `execjob_begin` or `execjob_prologue` hook | queue `PRE_EXEC` |
| Clean up the node after the job | `Epilog` | `execjob_epilogue` or `execjob_end` hook | queue `POST_EXEC` |
| Watch node health | `HealthCheckProgram` | `exechost_periodic` hook | `elim` |
| Record finished jobs | `jobcomp.lua` | accounting logs, `execjob_end` hook | `lsb.acct`, `epsub` |

## How they were made and checked

Each script was written against the scheduler's own source or documentation, then run against a mock of that scheduler's interface with its own test cases. Each page says exactly what was checked. None of them has been run on your system, so treat them as a tested starting point and try them on a test cluster first.

If you want a rule that is not here, or a review of the policy you already run, [get in touch](/contact/). For the reasoning behind scheduler policy, see the [problem guides](/guides/) and [articles](/writing/).
