--[[
  cap-mincpus-per-node.lua
  Cap --mincpus at the node core count

  Reject --mincpus values that no node can satisfy. The option filters nodes
  by CPU count, so a value above the largest node leaves nothing eligible.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-mincpus-per-node/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CORES = 128 -- CPUs on the largest node

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.pn_min_cpus
  if want ~= slurm.NO_VAL16 and want > MAX_CORES then
    return reject("--mincpus=%d but the largest node has %d CPUs.", want, MAX_CORES)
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
