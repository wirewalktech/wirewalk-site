"""Hub page text for the scheduler script libraries."""
import os

SLURM_INTRO = """
%(n)d small Lua scripts for Slurm, each doing one job: a `job_submit.lua` rule, a `cli_filter.lua` check, a
`jobcomp.lua` logger, a prolog, an epilog, a health check. Every script is a complete file you can read in a
minute, with its settings at the top, install steps, and the list of cases it was tested against.

Field, option and constant names were checked against the Slurm %(ver)s source. The scripts run under Lua 5.1
through 5.4. Together they pass %(cases)d test runs against a mock of the Slurm Lua interface. They have not
been run on your cluster, so start on a test controller.

[Download all scripts (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz){: .download-link}
[Run several rules together](/slurm-lua/job-submit-chain/){: .download-link}
[Start from a template](/slurm-lua/job-submit-skeleton/){: .download-link}
"""

SLURM_EXTRA = """
## How to use these scripts

**Pick the plugin type first.** Rules that must hold no matter what the user does belong in `job_submit.lua`,
which runs inside slurmctld. Friendly checks and defaults that should show up in the user's terminal belong in
`cli_filter.lua`, which runs inside `sbatch`, `salloc` and `srun` and can be bypassed. Anything that touches
the node (scratch directories, GPU state, stray processes) is a prolog, epilog or health check.

**One file per plugin.** Slurm loads a single `job_submit.lua`. The [rule chain loader](/slurm-lua/job-submit-chain/)
runs a list of rule files in order and stops at the first rejection, so you can keep each rule from this
library in its own file under `/etc/slurm/job_submit.d/`.

**Order rules on purpose.** Put rules that fill in defaults first, rules that route next, and rules that
reject last, so limits are checked against the final request.

**Unset is not nil.** Numeric `job_desc` fields the user did not set hold `slurm.NO_VAL`, `slurm.NO_VAL16` or
`slurm.NO_VAL64`, depending on the field width. Every script here compares against the right one.

**Keep slurmctld fast.** `job_submit.lua` and `jobcomp.lua` run inside the controller on every job. Scripts
that read a file or walk the job table say so under "Things to know".

Need a policy that is not here, or help rolling these out? [Tell us what you are trying to enforce](/contact/).
"""

PBS_INTRO = """
%(n)d Python hook scripts for OpenPBS and PBS Professional, each doing one job: checking a submission, routing
it to a queue, preparing or cleaning a node, or watching node health. Every hook is a single file with its
settings at the top, the `qmgr` commands to install it, and a note on how it was checked.

The `pbs` module attributes used were checked against %(ver)s. The hooks were exercised against a mock `pbs`
module, not on a live server, so import them on a test complex first.

[Download all hooks (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz){: .download-link}
[Slurm versions of these rules](/slurm-lua/){: .download-link}
"""

LSF_INTRO = """
%(n)d scripts for IBM Spectrum LSF, each doing one job: an `esub` that checks or rewrites a submission, an
`elim` that reports a load index, a pre- or post-execution script, a job starter. Every script is a single
file with its settings at the top and the configuration lines needed to install it.

Variable names and output formats were checked against %(ver)s. The scripts were run against sample
submission parameter files, not on a live LSF cluster, so try them on a test queue first.

[Download all scripts (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz){: .download-link}
[Slurm versions of these rules](/slurm-lua/){: .download-link}
"""

NAMES = {"slurm-lua": ("Slurm Lua script library", "job_submit.lua and cli_filter.lua rules, jobcomp and burst buffer scripts, prologs, epilogs, health checks and admin tools, all in Lua."),
         "pbs-hooks": ("PBS hook script library", "Python hooks for OpenPBS and PBS Professional: queuejob and modifyjob checks, routing, execjob prologue and epilogue, periodic node checks."),
         "lsf-scripts": ("LSF esub and elim script library", "esub submission checks, elim load indices, pre- and post-execution scripts and job starters for IBM Spectrum LSF.")}


def write_parent(site, counts, write, yq):
    total = sum(counts.values())
    names = {"slurm-lua": "Slurm", "pbs-hooks": "PBS", "lsf-scripts": "LSF"}
    scheds = ", ".join(names[k] for k in counts)
    desc = "%d single-purpose scheduler scripts for %s: submission rules, routing, prologs, epilogs and health checks, each with source, settings and install steps." % (total, scheds)
    fm = ["---", "layout: resource", "title: HPC scheduler script libraries", "seo_title: " + yq("%d HPC scheduler scripts for %s" % (total, scheds)),
          "description: " + yq(desc), "permalink: /scheduler-scripts/", "parent_url: /guides/", "parent_title: Problem guides",
          "nav_section: guides", "eyebrow: Ready-to-adapt policy scripts", "summary: " + yq(desc), "---", ""]
    b = ["Most scheduler policy is a handful of small rules: require a time limit, keep CPU jobs off GPU nodes, clean up scratch, drain a node with a bad DIMM. "
         "These libraries collect those rules as short, single-purpose scripts you can read, adapt and install one at a time.\n",
         '<div class="resource-grid">']
    for lib, n in counts.items():
        b.append('<section class="resource-card"><h2><a href="/%s/">%s</a></h2><p>%s</p><p class="small muted">%d scripts</p></section>' % (lib, NAMES[lib][0], NAMES[lib][1], n))
    b.append("</div>\n")
    if len(counts) > 1:
        b.append("## Where the same rule lives in each scheduler\n")
        b.append("| What you want to do | Slurm | PBS | LSF |\n|---|---|---|---|")
        b.append("| Check or rewrite a submission | `job_submit.lua` (in slurmctld) | `queuejob` hook (in the server) | `esub` (on the submission host) |")
        b.append("| Check a change to a queued job | `slurm_job_modify()` in `job_submit.lua` | `modifyjob` hook | `esub` (bmod) |")
        b.append("| Run something on the node before the job | `Prolog` | `execjob_begin` or `execjob_prologue` hook | queue `PRE_EXEC` |")
        b.append("| Clean up the node after the job | `Epilog` | `execjob_epilogue` or `execjob_end` hook | queue `POST_EXEC` |")
        b.append("| Watch node health | `HealthCheckProgram` | `exechost_periodic` hook | `elim` |")
        b.append("| Record finished jobs | `jobcomp.lua` | accounting logs, `execjob_end` hook | `lsb.acct`, `epsub` |")
        b.append("")
    b.append("## How they were made and checked\n")
    b.append("Each script was written against the scheduler's own source or documentation, then run against a mock of that scheduler's interface with its own test cases. "
             "Each page says exactly what was checked. None of them has been run on your system, so treat them as a tested starting point and try them on a test cluster first.\n")
    b.append("If you want a rule that is not here, or a review of the policy you already run, [get in touch](/contact/). For the reasoning behind scheduler policy, see the [problem guides](/guides/) and [articles](/writing/).")
    write(os.path.join(site, "scheduler-scripts", "index.md"), "\n".join(fm) + "\n".join(b) + "\n")
