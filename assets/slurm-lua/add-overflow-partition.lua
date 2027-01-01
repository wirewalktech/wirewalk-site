--[[
  add-overflow-partition.lua
  Add an overflow partition to every request

  Append a second partition to single-partition requests so the job starts
  in whichever has room first. A common way to let jobs spill onto idle
  condo or preemptible nodes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/add-overflow-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local OVERFLOW = { batch = "long" } -- primary partition -> overflow partition

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  local names = partitions_of(job_desc)
  if #names == 1 and OVERFLOW[names[1]] then
    job_desc.partition = names[1] .. "," .. OVERFLOW[names[1]]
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
