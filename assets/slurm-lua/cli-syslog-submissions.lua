--[[
  cli-syslog-submissions.lua
  Send a syslog line for every client submission

  Log each successful submission to the login node's syslog with user, job
  id and command type. Gives security teams a record on the login node that
  users cannot edit.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-syslog-submissions/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  slurm.cli_store(0, options["type"])
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  local kind = slurm.cli_retrieve(0) or "?"
  os.execute(string.format("logger -t slurm-cli -p user.info 'user=%s type=%s job=%d'",
                           (os.getenv("USER") or "?"):gsub("[^%w_%.%-]", ""), kind, job_id))
  return slurm.SUCCESS
end

return slurm.SUCCESS
