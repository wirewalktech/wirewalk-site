--[[
  block-account-in-partition.lua
  Block certain accounts from certain partitions

  Keep listed accounts out of listed partitions with a clear message, for
  cases where AllowAccounts would need every other account spelled out.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-account-in-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BLOCKED = {                       -- partition -> accounts kept out
  gpu = { teaching = true, trial = true },
}

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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
  local account = job_desc.account or job_desc.default_account or ""
  for _, name in ipairs(partitions_of(job_desc)) do
    if BLOCKED[name] and BLOCKED[name][account] then
      return reject("Account %s cannot submit to partition %s.", account, name)
    end
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
