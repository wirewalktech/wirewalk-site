#!/usr/bin/env lua
--[[
  srunprolog-log-step.lua
  Log each srun step launch on the submit host

  Write a syslog line on the host where srun runs each time a step is
  launched, with job and step ids. Shows how a workflow actually drives the
  scheduler.

  Standalone Lua program for Slurm SrunProlog.
  It runs as the user on the submit host just before srun launches a step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/srunprolog-log-step/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


os.execute(string.format("logger -t srun-prolog 'user=%s job=%s step=%s'", (os.getenv("USER") or "?"):gsub("[^%w_%.%-]", ""),
                         (os.getenv("SLURM_JOB_ID") or "?"):gsub("[^%d]", ""), (os.getenv("SLURM_STEP_ID") or "?"):gsub("[^%d]", "")))
