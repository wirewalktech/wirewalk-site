--[[
  route-by-time-limit.lua
  Route jobs to a partition by time limit

  Choose a partition from the time limit when the user named none: short
  jobs to the debug partition, long ones to the long partition, the rest to
  the default.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-by-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local RULES = {                               -- first match wins; upto is in minutes
  { upto = 30,   partition = "debug" },
  { upto = 2880, partition = "batch" },
}
local LONGEST = "long" -- anything longer, including UNLIMITED

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  for _, rule in ipairs(RULES) do
    if t ~= slurm.INFINITE and t <= rule.upto then
      job_desc.partition = rule.partition
      return slurm.SUCCESS
    end
  end
  job_desc.partition = LONGEST
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
