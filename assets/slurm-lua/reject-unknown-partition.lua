--[[
  reject-unknown-partition.lua
  Reject unknown or inaccessible partition names

  Reject a partition name the user cannot use and list the ones they can.
  part_list only holds partitions the submitting user may access, so the
  list in the message is specific to them.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-unknown-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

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
  for _, name in ipairs(partitions_of(job_desc)) do
    if part_list[name] == nil then
      local names = {}
      for n in pairs(part_list) do names[#names + 1] = n end
      table.sort(names)
      return reject_with(slurm.ESLURM_INVALID_PARTITION_NAME,
                         "Partition '%s' does not exist or is not open to you. You can use: %s.",
                         name, table.concat(names, ", "))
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
