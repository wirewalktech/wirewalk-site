--[[
  cap-excluded-nodes.lua
  Limit how many nodes a job may exclude

  Reject --exclude lists that name more than a few nodes or use wide ranges.
  Excluding half the cluster is a back door to choosing nodes by hand.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-excluded-nodes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_EXCLUDED = 4

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local list = job_desc.exc_nodes
  if list == nil then return slurm.SUCCESS end
  local count = 0
  for item in list:gmatch("[^,]+") do
    local lo, hi = item:match("%[(%d+)%-(%d+)%]")
    if lo then count = count + tonumber(hi) - tonumber(lo) + 1 else count = count + 1 end
  end
  if count > MAX_EXCLUDED then
    return reject("--exclude names about %d nodes; at most %d may be excluded. Report bad nodes to the HPC team instead.", count, MAX_EXCLUDED)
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
