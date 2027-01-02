---
layout: post
title: Qualify Slurm SPANK options across launcher and compute-task contexts
seo_title: "Slurm 25.11 SPANK: Plugin Context and Job Environment Qualification"
description: Validate SPANK plugin release consistency, option registration, per-context environment APIs and task-level markers before admitting an HPC software rollout.
summary: A rank and context evidence gate detects a stale remote value, missing task and mixed plugin release; a read-only marker plugin is proposed for an isolated Slurm canary.
date: "2027-01-02T07:33:42-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/slurm-spank-context-option-handoff-qualification/
tags: [HPC, Slurm, SPANK, Deployment, Scheduling, Plugin, Reliability]
content_type: Technical guide
domain: HPC scheduler plugin deployment and task launch correctness
reference_topics: [schedulers, provisioning, reliability, software-environments, benchmarking]
---

Clusters use Slurm plugins to integrate launch policy, prologs, environment preparation, container runtimes and instrumentation. A plugin can appear to work on a login node while the remote tasks receive another option value or no marker at all. This is especially plausible during a rolling scheduler and software-image change, when the launcher and compute daemons may be reading different plug-stack configuration or plugin binaries. Rather than trust successful option parsing, qualify the complete launcher-to-task handoff for each supported launch mode before promoting a plugin release.

This procedure is scoped to Slurm 25.11.0, whose [archived SPANK manual](https://slurm.schedmd.com/archive/slurm-25.11.0/spank.html) documents the Stackable Plug-in Architecture for Node and job launch controls. Review the exact installed scheduler build, plugin dependencies and [version-pinned SPANK header](https://raw.githubusercontent.com/SchedMD/slurm/slurm-25-11-0-1/slurm/spank.h) before building a plugin. The article uses a harmless fixed marker to test conveyance; it does not implement a GPU admission, security, entitlement or isolation policy. A real enforcement mechanism needs independent authoritative validation in the privileged scheduler path. Do not treat an environment value printed by a job as a trusted security decision.

## Identify the five plugin execution contexts

The SPANK interface spans multiple processes and contexts. The context called local belongs to srun, whereas remote belongs to slurmstepd on a node executing a task. Allocation tools such as sbatch and salloc have an allocator context. A plugin loaded in the slurmd context can persist for the daemon lifetime and requires a daemon restart for a new plugin/configuration there to take effect. Job-script context covers the corresponding plugin prolog or epilog callbacks, with a separate address space on each invocation. Code and state local to one context are not implicitly shared with any other context.

The manual also specifies which callback hooks run in each context. In remote context there are task-level hooks, including a privileged pre-drop callback and the task-init callback just before exec. A plugin's privileged hook is not the place to blindly trust user-provided options. For a simple handoff marker, choose the ordinary task initialization phase and restrict all values to a small allowlist. The local and allocator paths use ordinary process environment functions to read/set environment variables. Remote hooks use spank_getenv, spank_setenv and related interfaces to manipulate the job environment. Modifying the daemon process environment by mistake does not establish what will reach the user task.

```text
launcher or allocator
  plugin version + option registration
           |
  syntax/value confirmation (local callback)
           |
  explicit option handoff to slurmstepd
           |
  remote plugin version + option retrieval
           |
  task-init marker in job environment
           |
  task rank/host readback
           |
  reconcile complete allocation roster
```

A plugin option that should be supported in both direct and allocation-utility paths must be registered in every relevant context. The documented spank_option_register function is invoked from slurm_spank_init. A static spank_options table does not provide support for sbatch/salloc option registration. The callback handles options arriving from both command-line and supported environment option sources; the manual specifies that environment-supplied options are processed before command-line options, so a command-line override must be tested explicitly rather than assuming a single callback invocation. An accepted local option is checked again on the remote side. A remote getter should be used only from its documented callbacks and not treated as a magic cross-process shared variable.

| Context or boundary | Qualification evidence |
| --- | --- |
| Login / allocation tooling | Exact loaded build, effective plug-stack source, registration and callback return |
| Remote node launch | Exact plugin build, registration, validated option for the step |
| Task execution | Complete rank/node roster and expected marker inside each process |
| Other contexts | No unintended option state, privileged action or persistent side effect |
| Change management | Versioned build digest, scheduler ABI and staged activation or restart requirements |
| Error path | Clean step failure or explicit hold when required functionality is missing |

The plug-stack manual defines required and optional behavior and contains detailed error-handling tables. Read the actual callback table for the chosen launcher/context; do not assume every callback failure drains a node, fails an entire allocation or behaves identically when used from sbatch versus srun. In particular a warning from an optional plugin is not an enforcement signal. For a canary, a missing or wrong marker must be treated as an independent acceptance failure even if Slurm reports a successful job.

## Test the acceptance predicate before loading a plugin

The fixture uses a synthetic two-node, four-rank allocation. It represents one local value, per-node remote options and a per-rank task marker from a chosen release. Reject a wrong value, duplicate rank, incomplete rank roster or a stale build. This is a policy/coverage checker, not a SPANK runtime emulator. The expected rank mapping is provided by the fictional allocation and must be collected from the real granted allocation and step contract on a target cluster rather than inferred from node names.

Save as spank_admission_gate.py.

```python
# Synthetic local/remote option and task evidence; not Slurm.
def gate(local, remote, rows, expected, allowed=("alpha","beta")):
    if local not in allowed:
        return "local_option"
    if not remote or any(v != local for v in remote.values()):
        return "remote_option"
    actual = {}
    for node,rank,value,plugin in rows:
        if rank in actual:
            return "duplicate_rank"
        if node not in remote or value != local:
            return "task_handoff"
        if plugin != "release-A":
            return "plugin_version"
        actual[rank] = node
    if actual != expected:
        return "rank_coverage"
    return "PASS"

expected={0:"node-a",1:"node-b",2:"node-a",3:"node-b"}
rows=[(node,r,"beta","release-A") for r,node in expected.items()]
remote={"node-a":"beta","node-b":"beta"}
cases=[
    ("all_contexts", "beta",remote,rows,"PASS"),
    ("invalid_local", "other",remote,rows,"local_option"),
    ("stale_remote", "beta",{**remote,"node-b":"alpha"},rows,"remote_option"),
    ("task_env_stale", "beta",remote,rows[:1]+[("node-b",1,"alpha","release-A")]+rows[2:],"task_handoff"),
    ("wrong_build","beta",remote,rows[:1]+[("node-b",1,"beta","release-B")]+rows[2:],"plugin_version"),
    ("missing_rank","beta",remote,rows[:-1],"rank_coverage"),
    ("duplicate_rank","beta",remote,rows+[rows[-1]],"duplicate_rank")
]
for name,local,seen,data,expect in cases:
    result=gate(local,seen,data,expected)
    assert result==expect
    print(name,result)
```

```console
$ python spank_admission_gate.py
all_contexts PASS
invalid_local local_option
stale_remote remote_option
task_env_stale task_handoff
wrong_build plugin_version
missing_rank rank_coverage
duplicate_rank duplicate_rank
```

The fixture prints actual model results from local execution. It does not establish Slurm plugin loading, MPI placement, job environment delivery or cancellation behavior. In a native evidence bundle, attach the administrator-controlled build hashes and scoped logs separately from the task's marker because a job itself can print arbitrary text. A stale plugin could intentionally or inadvertently report the expected release string without using the intended binary.

## Prepare an isolated marker plugin canary

The following C snippet is proposed for a disposable administrator-managed Slurm test partition using its exact installed SPANK development headers; it has not been compiled or run here. The two accepted values are neutral sentinels, not real tenant options. It registers in local, allocator and remote contexts, validates the argument in the option callback, and retrieves the actual supplied value during the remote task-init hook. It writes two marker variables to the task environment. The marker has no secrets, file I/O, shell execution, resource access or privileged operation.

```c
#include <slurm/spank.h>
#include <string.h>
#include <stddef.h>

SPANK_PLUGIN(ww_qual_canary, 1);

static int color_ok(const char *s) {
    return s && (strcmp(s,"alpha")==0 || strcmp(s,"beta")==0);
}
static int option_cb(int val, const char *arg, int remote) {
    (void)val; (void)remote;
    return color_ok(arg) ? 0 : -1;
}
static struct spank_option choice = {
    "ww-qual-color", "alpha|beta", "Canary marker only",
    1, 1, option_cb
};

int slurm_spank_init(spank_t sp, int argc, char **argv) {
    (void)argc; (void)argv;
    spank_context_t ctx = spank_context();
    if (ctx != S_CTX_LOCAL && ctx != S_CTX_ALLOCATOR
        && ctx != S_CTX_REMOTE) return 0;
    return spank_option_register(sp,&choice)==ESPANK_SUCCESS ? 0 : -1;
}
int slurm_spank_task_init(spank_t sp, int argc, char **argv) {
    (void)argc; (void)argv;
    if (spank_context()!=S_CTX_REMOTE) return 0;
    char *arg = NULL;
    const char *marker = "unset";
    spank_err_t rc = spank_option_getopt(sp,&choice,&arg);
    if (rc == ESPANK_SUCCESS) {
        if (!color_ok(arg)) return -1;
        marker = arg;
    }
    if (spank_setenv(sp,"WW_QUAL_COLOR",marker,1)!=ESPANK_SUCCESS)
        return -1;
    if (spank_setenv(sp,"WW_QUAL_RELEASE","release-A",1)!=ESPANK_SUCCESS)
        return -1;
    return 0;
}
```

The unset marker intentionally causes an explicit-option handoff acceptance test to fail if option retrieval does not report success. Do not reuse this neutral behavior in an enforcing plugin: a real plugin must distinguish missing, invalid, unauthorized and internal-error states according to its contract. The supplied callback performs syntax/allowlist validation only. It neither authenticates the user nor allocates a resource.

Prepare and inspect the canary build on the exact Slurm version outside production. Compile with the release's installed headers, matching architecture and compiler/linker conventions, then record the resulting binary digest. Install under an administrator-owned test path, not one writable by job users. The proposed build command assumes the headers are in the compiler's normal include search path; if not, locate the approved development package rather than downloading arbitrary replacements. Do not promote an unsigned, unknown or mismatched shared object loaded by a privileged service.

```bash
cc -fPIC -shared -Wall -Wextra -o ww_qual_canary.so ww_qual_canary.c
sha256sum ww_qual_canary.so
```

The lab operator should stage the plug stack using the documented PlugStackConfig location and preserve the previous configuration. Introduce this canary as optional only in an isolated test environment so it cannot become a prerequisite for unrelated jobs. The [25.11.0 srun reference](https://slurm.schedmd.com/archive/slurm-25.11.0/srun.html) documents the launcher and task-label option. Within the dedicated allocation, confirm that the canary option appears as intended in the approved launcher help, and run a small explicit-option step. The example commands are proposed; option parsing, task context and plugin ABI must be established on that installation.

```bash
srun --help
sbatch --help
salloc --help
srun --ntasks=2 --label --ww-qual-color=beta /bin/sh -c 'printf "%s %s %s\n" "$SLURM_PROCID" "$WW_QUAL_COLOR" "$WW_QUAL_RELEASE"'
```

Reconcile each observed task to the granted step and node. Require the expected beta marker and administrator-verified release identity on both ranks. Repeat for alpha and an explicit environment/CLI precedence test using the actual documented option mechanism and scoped canary launch; require an invalid color to be rejected without exercising a privileged effect. Test sbatch/salloc registration and actual batch/nested step conveyance separately, rather than assuming srun's direct pathway proves those contexts. Use bounded scheduler walltime and collect task exit status, callback and relevant daemon log evidence in a private run record.

A deployment gate needs successful valid launches, deliberate rejection of invalid input, complete rank/marker observations, matching binary/stack provenance across login and compute nodes, and no impact on unrelated jobs. Do not restart production slurmd or change clusters to make the canary pass; on any failure, stop test launch, remove the optional isolated plug-stack entry through the test environment's approved change path and restore the previous version. Daemon-persistent context changes require the documented restart plan. Related controls: [Slurm exact versus overlapping step resource admission](/writing/slurm-exact-overlap-job-step-admission/) and [Slurm memory binding against actual node topology](/writing/slurm-memory-binding-local-rank-topology-qualification/). Correct option handoff is complementary to actual CPU, memory and device placement validation.
