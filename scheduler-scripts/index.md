---
layout: resource
title: HPC scheduler script libraries
seo_title: "475 HPC scheduler scripts for Slurm"
description: "475 single-purpose scheduler scripts for Slurm: submission rules, routing, prologs, epilogs and health checks, each with source, settings and install steps."
permalink: /scheduler-scripts/
parent_url: /guides/
parent_title: Problem guides
nav_section: guides
eyebrow: Ready-to-adapt policy scripts
summary: "475 single-purpose scheduler scripts for Slurm: submission rules, routing, prologs, epilogs and health checks, each with source, settings and install steps."
---
Most scheduler policy is a handful of small rules: require a time limit, keep CPU jobs off GPU nodes, clean up scratch, drain a node with a bad DIMM. These libraries collect those rules as short, single-purpose scripts you can read, adapt and install one at a time.

<div class="resource-grid">
<section class="resource-card"><h2><a href="/slurm-lua/">Slurm Lua script library</a></h2><p>job_submit.lua and cli_filter.lua rules, jobcomp and burst buffer scripts, prologs, epilogs, health checks and admin tools, all in Lua.</p><p class="small muted">475 scripts</p></section>
</div>

## How they were made and checked

Each script was written against the scheduler's own source or documentation, then run against a mock of that scheduler's interface with at least two cases. Each page says exactly what was checked. None of them has been run on your system, so treat them as a tested starting point and try them on a test cluster first.

If you want a rule that is not here, or a review of the policy you already run, [get in touch](/contact/). For the reasoning behind scheduler policy, see the [problem guides](/guides/) and [articles](/writing/).
