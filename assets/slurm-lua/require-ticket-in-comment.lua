--[[
  require-ticket-in-comment.lua
  Require a ticket number for restricted partitions

  Accept jobs in selected partitions only when the comment carries a ticket
  reference, tying each use of scarce hardware to an approved request.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-ticket-in-comment/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NEEDS_TICKET = { bigmem = true }
local TICKET_PATTERN = "HPC%-%d+" -- Lua pattern
local EXAMPLE = "HPC-1234"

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
  for _, name in ipairs(partitions_of(job_desc)) do
    if NEEDS_TICKET[name] and not (job_desc.comment or ""):match(TICKET_PATTERN) then
      return reject("Partition %s needs an approved request. Add --comment=%s", name, EXAMPLE)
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
