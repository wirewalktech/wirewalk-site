--[[
  cli-write-job-id-file.lua
  Write the new job id to a file

  After submission, write the job id to the file named in an environment
  variable. Makes it easy for wrapper scripts and CI pipelines to pick up
  the id without parsing sbatch output.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-write-job-id-file/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ENV_NAME = "SLURM_JOBID_FILE"

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  local path = os.getenv(ENV_NAME)
  if path == nil or path == "" then return slurm.SUCCESS end
  local fh = io.open(path, "w")
  if fh ~= nil then
    fh:write(string.format("%d\n", job_id))
    fh:close()
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
