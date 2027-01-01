--[[
  cli-log-submission.lua
  Print the job id and a status command after submit

  After a successful submission, print the job id with the exact squeue and
  scancel commands for it. Small, but it answers the first question every
  new user asks.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-log-submission/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  slurm.cli_store(0, options["type"])
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  local kind = slurm.cli_retrieve(0)
  if kind == "sbatch" then
    client_note("Job %d submitted. Status: squeue -j %d   Cancel: scancel %d", job_id, job_id, job_id)
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
