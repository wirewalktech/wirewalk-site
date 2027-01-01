--[[
  inject-script-preamble.lua
  Insert a site preamble into every batch script

  Add a line right after the shebang that sources a site profile, so every
  batch job starts with the same module setup and environment regardless of
  the user's dotfiles.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/inject-script-preamble/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PREAMBLE = ". /etc/profile.d/site-hpc.sh" -- one shell line added after the shebang

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local script = job_desc.script
  if script:find(PREAMBLE, 1, true) then return slurm.SUCCESS end
  local first, rest = script:match("^(#![^\n]*\n)(.*)$")
  if first and (first:find("bash", 1, true) or first:match("/sh%s*$") or first:match("/sh\n")) then
    job_desc.script = first .. PREAMBLE .. "\n" .. rest
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
