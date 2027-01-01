--[[
  cli-default-kill-on-bad-exit.lua
  Default srun --kill-on-bad-exit

  Make srun terminate the whole step as soon as any task exits non-zero. A
  crashed MPI rank then ends the job immediately instead of leaving the rest
  hanging until the time limit.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-kill-on-bad-exit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "srun" then options["kill-on-bad-exit"] = "1" end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
