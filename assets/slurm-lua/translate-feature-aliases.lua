--[[
  translate-feature-aliases.lua
  Translate old feature names to current ones

  Rewrite retired feature names in --constraint to their replacements, so
  scripts written for the previous hardware generation keep working after a
  refresh.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/translate-feature-aliases/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALIASES = { broadwell = "skylake", k80 = "t4", opa = "ib" } -- old -> new

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.features
  if want == nil then return slurm.SUCCESS end
  local rewritten = want:gsub("[%a_][%w_%-%.]*", function(name) return ALIASES[name] or name end)
  if rewritten ~= want then job_desc.features = rewritten end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
