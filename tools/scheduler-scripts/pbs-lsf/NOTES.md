# PBS and LSF script collections: verification notes

Date of verification: 2027-01-01. Nothing here was run on a live scheduler.

## What is in this directory

| Path | Contents |
| --- | --- |
| `pbs/scripts/*.py` | 118 standalone PBS scripts: 113 hooks, 5 admin utilities (4 in admin-utilities, 1 in licenses) |
| `lsf/scripts/*.sh`, `*.py` | 88 standalone LSF scripts (82 bash, 6 Python) |
| `pbs/catalog.json`, `lsf/catalog.json` | Catalogs in the agreed format |
| `specs/` | The single source for every script: code, CONFIG block, catalog text and test cases |
| `tools/build.py` | Renders `specs/` into the scripts, catalogs and `tests/cases/*.json` |
| `tools/build_api.py` | Regenerates `tests/confirmed_pbs_api.json` from an OpenPBS checkout |
| `tests/run_all.py` | The one test runner |
| `tests/mockpbs/pbs.py` | Mock of the PBS hook module |
| `tests/confirmed_pbs_api.json` | Names extracted from the OpenPBS sources |
| `tests/confirmed_lsf_names.json` | Every LSB_/LSF_/LS_ name the LSF scripts use, with the doc page that confirms it |

The scripts and catalogs are generated. Edit `specs/`, then run
`python3 tools/build.py && python3 tests/run_all.py`. The build refuses
entries that break the contract (title over 60 characters, description outside
120 to 155, missing scheduler name, unknown category or related slug, fewer
than two tests, dash characters or banned words in prose).

## Counts

PBS, 118 scripts: submission-validation 17, defaults-autofill 11,
queue-routing 9, accounting-projects 7, priority-fairness 7, gpu-policy 8,
arrays-interactive 6, hygiene 7, reservations-maintenance 5, licenses 2,
node-setup-cleanup 10, health-load 9, audit-notify 9, energy-power 4,
containers 3, admin-utilities 4.

LSF, 88 scripts: submission-validation 15, defaults-autofill 8,
queue-routing 5, accounting-projects 4, priority-fairness 4, gpu-policy 5,
arrays-interactive 4, hygiene 5, reservations-maintenance 2, licenses 2,
containers 3, audit-notify 6, node-setup-cleanup 5, health-checks 3,
energy-power 3, load-indices 9, job-starters 3, admin-utilities 2.

By kind, LSF: esub 53, epsub 2, eexec 1, pre-exec 4, post-exec 3, host
pre-exec, host post-exec and combined 7, elim 11, job starter 4, admin utility 3.

The target was about 150 each. I stopped at 118 and 88 because the remaining
ideas were either near-duplicates or things the scheduler already does with a
one-line setting. See "Dropped" below.

## Test summary

```
$ python3 tests/run_all.py
PBS: 118 scripts, 414 cases, 0 failures
LSF: 88 scripts, 343 cases, 0 failures, shellcheck on
```

What the runner does, and does not, establish:

* PBS hooks: `py_compile`; a static scan (AST) that every `pbs.<name>`, every
  attribute name and every literal resource name is in
  `confirmed_pbs_api.json` or is plain Python; then each hook is executed
  against the mock with its cases. The mock raises on attribute names OpenPBS
  does not define, exposes event parameters only for the events that carry
  them, and enforces the per-event "what may be set" rules copied from
  `is_attrib_val_settable()`. The runner also requires that a hook's cases
  take at least two different paths (outcome, attributes set, log output or
  files changed).
* LSF: `bash -n` and shellcheck at warning level, or `py_compile`; a static
  scan that every LSB_/LSF_/LS_ token is in `confirmed_lsf_names.json`; esubs
  run against fabricated parameter files with the exit code and the contents
  of the modify files checked, including that an aborting esub wrote nothing;
  elims run once with commands stubbed and the first update line checked
  against `count name value ...`; pre-exec, post-exec, starters and utilities
  run with a fabricated environment.
* None of this shows that a script does the right thing on a real cluster.
  The mock checks that hooks use the API correctly; it does not emulate the
  server, scheduler or MoM. Every catalog `tested` field says so.

## PBS: what was verified and where

Source: https://github.com/openpbs/openpbs at commit
`cd7ab5edaf03dcac2f1cb9e2f42d75eb117d468a` (committed 2026-04-10), cloned
read-only to `/home/claude/ref-openpbs`. No code from it was executed.

| Fact | Where it was read |
| --- | --- |
| Event names and `pbs.QUEUEJOB`-style constants, log levels, node state bits, MGR_CMD/MGR_OBJ/BATCH_OP constants | `src/lib/Libpython/module_pbs_v1.c` (`INSERT_INT_CONSTANT`) |
| Event parameters per event (job, job_o, src_queue, resv, resv_o, vnode, vnode_o, vnode_list, vnode_list_fail, job_list, resv_list, progname, argv, env, pid, management, aoe) | `src/lib/Libpython/pbs_python_svr_internal.c` (`_pbs_python_event_set`) and the `PY_EVENT_PARAM_*` defines |
| `e.accept()`, `e.reject()`, `e.requestor`, `e.requestor_host`, `e.hook_name`, `e.type`, `e.freq`; special requestors PBS_Server, Scheduler, pbs_mom | `src/modules/python/pbs/v1/_svr_types.py`, docstring in `pbs_python_svr_internal.c` |
| `pbs.server()` and its `queue()`, `job()`, `vnode()`, `resv()`, `jobs()`, `vnodes()`, `queues()`, `resvs()`; job methods `rerun()`, `delete()`, `in_ms_mom()`, `stdout_file()`, `stderr_file()`; vnode `extract_state_strs()`; management and server_attribute fields | `_svr_types.py` |
| `pbs.duration`, `pbs.size`, `pbs.size_to_kbytes`, `pbs.select`, `pbs.place`, `pbs.hold_types`, `pbs_env` and its read-only variables, `pbs_resource` behaviour for undefined resources | `src/modules/python/pbs/v1/_base_types.py` |
| Job, vnode, queue, reservation and server attribute names | `src/lib/Libattr/master_*_attr_def.xml` with `src/include/pbs_ifl.h` |
| Built-in resource names and types | `src/lib/Libattr/master_resc_def_all.xml` |
| Which job attributes a hook may set; runjob may set only Hold_Types, Execution_Time, project, Error_Path, Output_Path, Resource_List, Variable_List, depend, create_resv_from_job (and vnode state); movejob only queue; attach and resize nothing; Variable_List only by item | `is_attrib_val_settable()` in `pbs_python_svr_internal.c`, attribute flags in the XML |
| In queuejob, `job.queue` comes from the request destination and is empty when no -q was given | `pbs_python_svr_internal.c`, queuejob branch |
| umask attribute is stored as decimal digits and read back as octal; default 077 | `src/resmom/start_exec.c` |
| Hook attributes event, order, alarm, freq, enabled, fail_action | `src/include/hook.h` |
| qstat JSON top-level key `Jobs`, pbsnodes JSON key `nodes` | `src/cmds/qstat.c`, `src/cmds/pbsnodes.c` |
| Accounting record types and the `user=`, `account="..."`, `project=`, `queue=` fields | `src/include/acct.h`, `src/server/accounting.c` |
| Idioms such as `e.job.Hold_Types = pbs.hold_types("s")`, `e.job.rerun()`, `e.vnode_list[name].state = pbs.ND_OFFLINE`, `e.env[...] = ...`, `pbs.REVERSE_MGR_CMDS` | hook bodies in `test/tests` (read, not run) |
| sched_config `server_dyn_res`, `dedicated_time`, preemption settings; MoM `$jobdir_root` | grep of `src/scheduler` and `src/resmom` |

### PBS points I could not settle from the source alone

These are stated in the affected scripts' caveats.

1. **Newer events.** jobobit, management, modifyvnode, modifyresv and
   postqueuejob exist at this commit. Older PBS Professional releases do not
   have them. Affected: update-allocation-ledger, write-job-end-record,
   mail-admin-on-abnormal-job-exit, audit-qmgr-changes, log-node-state-changes,
   lock-reservation-times.
2. **`max_run_subjobs`** and the `j` mail point are recent. Affected:
   default-array-run-limit, strip-subjob-mail-for-arrays.
3. **execjob_launch vnode_list.** set-omp-threads-at-launch assumes
   `resources_available.ncpus` there is the job's share on the host. Not
   confirmed.
4. **exechost_periodic state changes.** offline-node-on-failed-health-check
   sets the vnode state back to free from a MoM hook. Setting offline is an
   idiom in the OpenPBS tests; setting free from MoM I did not find there.
5. **Periodic server hook and `pbs.server().jobs()`.** Used by
   report-stuck-queued-jobs and report-long-down-nodes; not seen in the test
   corpus for that event.
6. **resvsub with start and end but no duration.** Whether
   `reserve_duration` is populated at resvsub time was not confirmed.
7. **`job.stdout_file()` with direct-write output.** Used by
   append-usage-summary-to-job-output.
8. **resources_used.energy from several MoMs.** record-job-energy sets it on
   the primary host only because I did not confirm how values from sister
   nodes are merged.
9. **cgroup path** in flag-oom-killed-jobs is a configurable template; the
   default is my understanding of the cgroups hook's systemd layout, not
   verified.
10. **`ngpus`** and the other custom resources (scratch, gpu_health, gpu_temp,
    gpu_model, load_ok, ib_ok, kernel_version, local_scratch_free,
    node_power_w, lic_solver) are site-defined, not part of OpenPBS. Each
    catalog install block includes the `qmgr create resource` line. The mock
    knows them only through `test_only_custom_resources`.
11. **nvidia-smi, chronyc, lmstat, ps, docker output formats** come from
    prior knowledge of those tools, not from documentation read in this
    session.

## LSF: what was verified and where

LSF is proprietary, so everything comes from documentation. Doc version:
IBM Spectrum LSF 10.1.0 (ibm.com/docs, collection SSWRJV_10.1.0). The IBM
page for the esub parameter table lost some variable names in text
extraction, so that table and the elim pages were cross-read on the LSF 9.1.3
mirror at hpc.dtu.dk. `tests/confirmed_lsf_names.json` maps every name used
to the page letters below.

| | URL | Used for |
| --- | --- | --- |
| A | https://www.ibm.com/docs/SSWRJV_10.1.0/lsf_admin/sub_exec_controls_enable.html | esub/epsub/eexec naming and location (LSF_SERVERDIR), LSB_SUB_PARM_FILE, LSB_SUB_MODIFY_FILE, LSB_SUB_MODIFY_ENVFILE, LSB_SUB_ABORT_VALUE, SUB_RESET, parameter table, LS_EXEC_T, LS_JOBPID |
| B | https://www.hpc.dtu.dk/lsf931/lsf_admin/sub_exec_controls_enable.html | Same table on 9.1.3, including names missing from A (LSB_SUB_JOB_NAME, LSB_SUB_PROJECT_NAME, LSB_SUB_USER_GROUP, LSB_SUB2_JOB_GROUP, LSB_SUB2_JOB_PRIORITY, LSB_SUB3_APP, LSB_SUB_MAX_NUM_PROCESSORS and others) |
| C | https://www.ibm.com/docs/en/SSWRJV_10.1.0/lsf_config_ref/lsf_envars_ref.html | Job, pre-exec, post-exec, epsub and elim environment variables |
| D | https://www.ibm.com/support/knowledgecenter/SSWRJV_10.1.0/lsf_config_ref/lsf.conf.lsb_esub_method.5.html | LSB_ESUB_METHOD |
| E | https://www.ibm.com/docs/en/SSWRJV_10.1.0/lsf_config_ref/lsf.conf.lsb_gpu_req.5.html | -gpu keywords (num, mode, mps, j_exclusive, aff, block, gpack), LSB_SUB4_GPU_REQ, GPU_REQ |
| F | https://www.hpc.dtu.dk/lsf931/lsf_admin/elim_config_enable_lsf.html | lsf.shared Resource columns, ResourceMap LOCATION, elim naming, update line format, 15 second rule, reconfig commands |
| G | https://www.hpc.dtu.dk/lsf931/lsf_admin/elim_behaviour_lsf.html | LSF_RESOURCES, LSF_MASTER, ELIM_ABORT_VALUE (default 97), MELIM restart behaviour |
| H | https://www.ibm.com/docs/en/SSWRJV_10.1.0/lsf_config_ref/lsb.queues.5.html | PRE_EXEC, POST_EXEC, HOST_PRE_EXEC, HOST_POST_EXEC, JOB_STARTER and %USRCMD, RUNLIMIT, INTERACTIVE, EXCLUSIVE, RERUNNABLE, REQUEUE_EXIT_VALUES, CORELIMIT, DISPATCH_WINDOW, LOCAL_MAX_PREEXEC_RETRY, LSB_PRE_POST_EXEC_USER, pre-exec exit code handling |
| I | https://www.hpc.dtu.dk/lsf931/lsf_admin/sub_exec_controls_behaviour.html | esub examples: reading the parameter file, writing the modify files, messages on stderr |
| J | https://www.ibm.com/docs/en/SSWRJV_10.1.0/lsf_config_ref/lsf.conf.lsf_unit_for_limits.5.html | LSF_UNIT_FOR_LIMITS exists |
| K | https://www.ibm.com/support/knowledgecenter/SSWRJV_10.1.0/lsf_admin/host_control_lsf.html | badmin hclose -C, hopen, ADMIN ACTION COMMENT |
| L | https://www.ibm.com/docs/en/SSWRJV_10.1.0/lsf_command_ref/bjobs.o.1.html | bjobs -o field names (not used by any script in the end) |
| M | https://www.ibm.com/support/knowledgecenter/SSWRJV_10.1.0/lsf_config_ref/lsf.conf.lsb_gpu_new_syntax.5.html | LSB_GPU_NEW_SYNTAX exists |
| N | https://www.hpc.dtu.dk/lsf931/lsf_admin/job_priority_config.html | MAX_USER_PRIORITY in lsb.params |

Pages were read through a fetch tool that returns a summary, not the raw
HTML, so each fact above is a paraphrase I asked for and checked for
consistency between the 10.1 and 9.1.3 pages where both exist.

Design choices that follow from the documentation:

* The IBM examples source `$LSB_SUB_PARM_FILE`. These scripts parse it with
  sed instead, so text in a job name or command line is never executed.
* Every esub does all its checks before its first write to a modify file,
  because an aborting esub must not write there. The test harness fails any
  case where that happens.
* "Option is required" esubs skip bmod and brestart (LSB_SUB_MODIFY,
  LSB_SUB_RESTART), whose parameter file holds only the changed options.
* CONFIG values are plain assignments, not environment overrides. An esub
  runs as the user, and a knob read from the environment would be a bypass.
* Every esub catalog entry that enforces policy carries the caveat that an
  esub is client-side and advisory.

### LSF points I could not confirm; flagged in caveats

1. **Unit of LSB_SUB_RLIMIT_RSS** in the parameter file. cap-memory-limit has
   a `LIMIT_UNIT_KB` knob and a caveat.
2. **How -Is, -Ip, -IS appear.** I rely on LSB_SUB_INTERACTIVE=Y being set for
   all interactive forms.
3. **Array specification inside LSB_SUB_JOB_NAME** (`name[1-100:2]%10`). This
   is how bsub -J works; the esub table does not spell it out. Affected:
   cap-array-size, default-array-slot-limit, block-arrays-in-queues,
   block-mail-on-large-arrays, default-output-file.
4. **LSB_SUB4_GPU_REQ value forms**, including "-" for the default request.
5. **Whether an empty value in LSB_SUB_MODIFY_ENVFILE unsets a variable.**
   clear-preload-variables.
6. **Quoting in the modify file.** Scripts write `NAME="value"` for strings
   and bare `Y`, `N`, `SUB_RESET` and integers.
7. **Fallback 97 for LSB_SUB_ABORT_VALUE.** bsub always sets the variable;
   the fallback only matters when a script is run by hand.
8. **The epsub copy of the parameter file.** Whether it reflects esub changes
   is not stated. print-submission-summary relies on LSB_SUB_JOB_QUEUE for
   the queue.
9. **Which account runs eexec**, and whether USER names the job owner when
   pre-exec and post-exec run as root through lsf.sudoers.
10. **LSB_JOBEXIT_STAT encoding.** The reference calls it the exit status; on
    versions I have seen it is the raw wait status. mail-admin-on-job-failure
    handles both and says so.
11. **What LSB_JOBFILENAME points at** on a given version.
    save-job-script-copy.
12. **What badmin hclose does to running jobs** was not on the page read.
13. **Job starter argument form.** Starters accept the user command either
    as separate words or as one string and are installed with `"%USRCMD"`.
14. Statements about native alternatives that name no verified parameter
    (default queue list, default job group, queue nice value, application
    profile container support, closing queues with badmin, root job refusal)
    come from prior knowledge. Parameter names I could not confirm in this
    session were removed from the prose: DEFAULT_QUEUE, DEFAULT_JOBGROUP,
    MAX_JOB_ARRAY_SIZE, NICE, USERS, LSF_ROOT_USER, CONTAINER,
    RESOURCE_RESERVE_PER_TASK, LSB_DEFAULTPROJECT, bgadd/bgmod, bjobs -A,
    lsload -l/-s, bhosts -s. The lsb.params reference page would not load.

## Dropped, and why

PBS:

* Hooks that rewrite `e.progname` and `e.argv` in execjob_launch (run the job
  in a container, wrap it with prlimit). The only example in the OpenPBS
  tests did not settle whether argv[0] is the program name, so I could not
  write them correctly.
* Per-user limits on queued jobs, running GPUs, debug-queue jobs. PBS has
  `max_queued`, `max_run_res` and friends; a hook would be a worse copy. The
  collection has the two cases the native limits cannot express (queued
  core-hours, interactive sessions across queues).
* Priority boost by walltime: `job_sort_formula` can use walltime directly.
* Separate caps for reservation duration, size and lead time: merged into one
  hook, since they differ only in which number is compared.
* Separate "submitted from /tmp" and "output path in /tmp" hooks: merged.
* A periodic hook that offlines nodes ahead of maintenance and onlines them
  after: depends on point 4 above and on dedicated time being the better tool.
* Removing variables from `Variable_List`: deletion through the hook API was
  not confirmed, so the hook rejects instead.
* X11 forwarding policy: could not confirm what the attribute holds at
  queuejob time.
* A qmgr hook inventory utility: did not verify the `qmgr list hook` output
  format.

LSF:

* Anything that needs the job ID or current job values inside an esub under
  bmod (for example "allow lowering the run limit but not raising it"). The
  parameter file for bmod does not carry them, so block-bmod-run-limit-increase
  blocks all run limit changes by non-admins and says so.
* Pending-job limits per user, SLA access control, advance reservation access
  checks, interactive-only queues: native configuration already does these.
* Esubs or tools that parse bjobs, bqueues or bhosts output (duplicate
  pending jobs, dependency validation, interactive session counts, a pending
  reason summary). I confirmed bjobs -o field names but not enough of the
  output conventions to parse them safely, so no script depends on them.
* An lsb.acct usage report: the record format is positional and I could not
  verify it.
* A minimum run limit esub and a scratch job starter: near-duplicates of
  other entries.
* Unsetting -B/-N through the modify file: SUB_RESET is documented for bmod;
  I did not confirm it for bsub, so block-mail-on-large-arrays rejects.

## Known limits of the test harness

* The mock's `pbs.size` and `pbs.duration` are reimplementations, not the C
  types. Scripts convert with `int()` and `pbs.size_to_kbytes()` rather than
  relying on operator details.
* The static attribute check accepts any attribute name that is either a
  confirmed PBS name or an attribute of a common Python type, so a wrong but
  plausible name such as `.name` on the wrong object is not caught.
* Elim tests read only the first update line, so rate calculations that need
  two samples (node-power-elim, oom-kill-count-elim) are tested for their
  first report only. Their catalog caveats or summaries say what is computed.
* Tests run as root in a container with TZ=UTC. Scripts that look up users
  were tested with root and daemon, or with `id` stubbed.
