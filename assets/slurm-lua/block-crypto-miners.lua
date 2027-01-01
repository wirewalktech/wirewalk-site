--[[
  block-crypto-miners.lua
  Reject batch scripts that launch crypto miners

  Reject scripts naming well-known mining programs or pool protocols, and
  log the attempt with the user name. A tripwire for compromised accounts as
  much as for misuse.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-crypto-miners/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SIGNATURES = { "xmrig", "minerd", "cpuminer", "stratum+tcp://", "ethminer", "nicehash" }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local lower = job_desc.script:lower()
  for _, word in ipairs(SIGNATURES) do
    if lower:find(word, 1, true) then
      slurm.log_error("job_submit: possible miner from user %s (uid %d): matched '%s'", tostring(job_desc.user_name), uid, word)
      return reject("This job was rejected by site policy. Contact the HPC team if you think this is a mistake.")
    end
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
