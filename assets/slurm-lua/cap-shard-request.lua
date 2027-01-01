--[[
  cap-shard-request.lua
  Cap GPU shard requests per job

  Limit the number of GPU shards one job may request. Shards are meant for
  small inference and notebook work; anything larger should take a whole
  GPU.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-shard-request/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_SHARDS = 8 -- per node, per job

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for item in string.gmatch(job_desc.tres_per_node or "", "[^,]+") do
    local n = item:match("^gres/shard[:%w_]-:(%d+)$") or item:match("^gres/shard:(%d+)$")
    if n and tonumber(n) > MAX_SHARDS then
      return reject("%s shards requested; the limit is %d. Ask for a whole GPU instead.", n, MAX_SHARDS)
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
