--[[
  alias-retired-partitions.lua
  Rewrite retired partition names to new ones

  Map old partition names onto their replacements at submit time, with a
  notice. Lets you rename or merge partitions without breaking every user
  script on the same day.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/alias-retired-partitions/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALIASES = { normal = "batch", k80 = "gpu" } -- old name -> new name

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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
  local names, changed = partitions_of(job_desc), false
  for i, name in ipairs(names) do
    if ALIASES[name] then
      note("Partition '%s' was renamed to '%s'. Please update your script.", name, ALIASES[name])
      names[i] = ALIASES[name]
      changed = true
    end
  end
  if changed then job_desc.partition = table.concat(names, ",") end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
