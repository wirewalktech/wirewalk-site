--[[
  cap-node-hours.lua
  Cap node-hours per Slurm job

  Limit nodes multiplied by walltime for a single job. Large jobs may run,
  and long jobs may run, but not both at once, which keeps one submission
  from reserving the machine for days.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-node-hours/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_NODE_HOURS = 2000 -- per job

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  if t == slurm.INFINITE then return reject("Give a real time limit so node-hours can be checked.") end
  local node_hours = node_count(job_desc) * t / 60
  if node_hours > MAX_NODE_HOURS then
    return reject("This job asks for %d node-hours; the limit is %d. Use fewer nodes or less time.",
                  math.floor(node_hours), MAX_NODE_HOURS)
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
