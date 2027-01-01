-- Mock of the Slurm Lua environment used to exercise the library scripts.
-- Field lists and defaults are injected from api.json (extracted from Slurm source).
local M = {}
local unpack = table.unpack or unpack
M.log = { user = {}, info = {}, error = {}, debug = {}, verbose = {} }
M.ran, M.wrote, M.stdout, M.stderr = {}, {}, {}, {}
M.is51 = (_VERSION == "Lua 5.1")

function M.install(A)
  local s = {}
  for k, v in pairs(A.consts) do s[k] = v end
  local function logger(bucket)
    return function(...) table.insert(M.log[bucket], string.format(...)) end
  end
  s.log_user, s.log_info, s.log_error = logger("user"), logger("info"), logger("error")
  s.log_verbose, s.log_debug, s.log_debug2, s.log_debug3, s.log_debug4 =
    logger("verbose"), logger("debug"), logger("debug"), logger("debug"), logger("debug")
  s.time_str2mins = function(t)
    if t == nil then return s.NO_VAL end
    t = tostring(t)
    local u = t:upper()
    if u == "UNLIMITED" or u == "INFINITE" or u == "-1" then return s.INFINITE end
    local d, rest = t:match("^(%d+)%-(.*)$")
    local days = 0
    if d then days = tonumber(d); t = rest end
    local p = {}
    for x in t:gmatch("[^:]+") do
      if not x:match("^%d+$") then return s.NO_VAL end
      p[#p + 1] = tonumber(x)
    end
    local mins
    if d then
      if #p == 1 then mins = p[1] * 60
      elseif #p == 2 then mins = p[1] * 60 + p[2]
      elseif #p == 3 then mins = p[1] * 60 + p[2] + math.ceil(p[3] / 60)
      else return s.NO_VAL end
    else
      if #p == 1 then mins = p[1]
      elseif #p == 2 then mins = p[1] + math.ceil(p[2] / 60)
      elseif #p == 3 then mins = p[1] * 60 + p[2] + math.ceil(p[3] / 60)
      else return s.NO_VAL end
    end
    return days * 1440 + mins
  end
  s.get_qos_priority = function(q) return (A.qos_prio or {})[q] or 0 end
  s.json_env = function() return "{}" end
  s.json_cli_options = function() return "{}" end
  local store = {}
  s.cli_store = function(k, v) store[k] = v end
  s.cli_retrieve = function(k) return store[k] end
  s.reservations = {}
  for name, r in pairs(A.resvs or {}) do s.reservations[name] = M.strict(r, A.resv_fields, "reservation") end
  s.jobs = {}
  for id, j in pairs(A.jobs or {}) do s.jobs[tostring(id)] = M.strict(j, A.jobrec_fields, "job") end
  slurm = setmetatable(s, { __index = function(_, k) error("slurm." .. tostring(k) .. " does not exist in the Slurm Lua API", 2) end })

  -- deterministic clock
  if A.now then
    local rt, rd = os.time, os.date
    os.time = function(t) if t then return rt(t) end return A.now end
    os.date = function(f, t) return rd(f, t or A.now) end
  end
  local env = A.env or {}
  os.getenv = function(k) return env[k] end
  -- files
  local files = A.files or {}
  local function reader(content)
    local pos, h = 1, {}
    function h:read(fmt)
      fmt = fmt or "l"
      fmt = tostring(fmt):gsub("^%*", "")
      if fmt:sub(1, 1) == "a" then local r = content:sub(pos); pos = #content + 1; return r end
      if fmt:sub(1, 1) == "n" then
        local a, b = content:find("^%s*-?%d+%.?%d*", pos)
        if not a then return nil end
        pos = b + 1; return tonumber((content:sub(a, b):gsub("%s", "")))
      end
      if pos > #content then return nil end
      local nl = content:find("\n", pos, true)
      local line
      if nl then line = content:sub(pos, nl - 1); pos = nl + 1 else line = content:sub(pos); pos = #content + 1 end
      return line
    end
    function h:lines() return function() return h:read("l") end end
    function h:close() return true, "exit", 0 end
    function h:write() return h end
    return h
  end
  io.open = function(path, mode)
    mode = mode or "r"
    if mode:sub(1, 1) == "r" then
      if files[path] == nil then return nil, path .. ": No such file or directory", 2 end
      return reader(files[path])
    end
    local h = {}
    M.wrote[path] = M.wrote[path] or ""
    if mode:sub(1, 1) == "w" then M.wrote[path] = "" end
    function h:write(...)
      for _, x in ipairs({ ... }) do M.wrote[path] = M.wrote[path] .. tostring(x) end
      return h
    end
    function h:close() files[path] = M.wrote[path]; return true end
    function h:flush() end
    function h:setvbuf() end
    return h
  end
  io.lines = function(path)
    local h = assert(io.open(path, "r"))
    return h:lines()
  end
  loadfile = function(path, mode, env)
    local src = files[path]
    if src == nil then return nil, "cannot open " .. tostring(path) end
    if loadstring then return loadstring(src, "@" .. path) end
    return load(src, "@" .. path, "t", env)
  end
  local popen = A.popen or {}
  io.popen = function(cmd, mode)
    table.insert(M.ran, cmd)
    if mode == "w" then
      local h = {}
      function h:write(...) return h end
      function h:close() return true, "exit", 0 end
      return h
    end
    local out, best = "", -1
    for pat, o in pairs(popen) do
      if cmd:find(pat, 1, true) and #pat > best then out = o; best = #pat end
    end
    return reader(out)
  end
  local exec = A.exec or {}
  os.execute = function(cmd)
    if cmd == nil then return true end
    table.insert(M.ran, cmd)
    local rc, best = 0, -1
    for pat, r in pairs(exec) do
      if cmd:find(pat, 1, true) and #pat > best then rc = r; best = #pat end
    end
    if M.is51 then return rc * 256 end
    if rc == 0 then return true, "exit", 0 end
    return nil, "exit", rc
  end
  os.remove = function(p) table.insert(M.ran, "os.remove " .. p); files[p] = nil; return true end
  os.rename = function(a, b) table.insert(M.ran, "os.rename " .. a .. " " .. b); files[b] = files[a]; files[a] = nil; return true end
  os.exit = function(c)
    if c == true or c == nil then c = 0 elseif c == false then c = 1 end
    error({ exit = c }, 0)
  end
  local function sink(t) local h = {}; function h:write(...) for _, x in ipairs({ ... }) do t[#t + 1] = tostring(x) end return h end
    function h:flush() end; function h:setvbuf() end; function h:close() end; return h end
  io.stdout, io.stderr = sink(M.stdout), sink(M.stderr)
  io.write = function(...) io.stdout:write(...) end
  print = function(...)
    local p = {}
    for i = 1, select("#", ...) do p[#p + 1] = tostring((select(i, ...))) end
    M.stdout[#M.stdout + 1] = table.concat(p, "\t") .. "\n"
  end
  arg = A.arg or {}
end

function M.strict(vals, fields, what)
  return setmetatable({}, {
    __index = function(_, k)
      if not fields[k] then error(what .. "." .. tostring(k) .. " is not a field Slurm exposes", 2) end
      return vals[k]
    end,
    __newindex = function(_, k, v)
      if what == "job_rec" and k == "admin_comment" and M.jobcomp then vals[k] = v; return end
      error(what .. " is read-only (tried to set " .. tostring(k) .. ")", 2)
    end,
  })
end

function M.job_desc(vals, A)
  local st = {}
  for k, v in pairs(vals) do st[k] = v end
  if st.environment then
    local e = st.environment
    st.environment = setmetatable({}, { __index = e, __newindex = function(_, k, v)
      if type(v) ~= "string" and type(v) ~= "number" then error("environment values must be strings", 2) end
      e[k] = tostring(v) end })
    M.envstore = e
  end
  M.store = st
  return setmetatable({}, {
    __index = function(_, k)
      local f = A.get[k]
      if not f then error("job_desc." .. tostring(k) .. " is not a readable job_desc field", 2) end
      local v = st[k]
      if v == nil then return A.def[k] end
      return v
    end,
    __newindex = function(_, k, v)
      if not A.set[k] then error("job_desc." .. tostring(k) .. " cannot be set from job_submit.lua", 2) end
      local kind = A.get[k]
      if kind == "num" then
        if type(v) ~= "number" and not (type(v) == "string" and tonumber(v)) then
          error("job_desc." .. k .. " needs a number, got " .. type(v), 2) end
        v = tonumber(v)
      elseif kind == "str" then
        if type(v) ~= "string" and type(v) ~= "number" then
          error("job_desc." .. k .. " needs a string, got " .. type(v), 2) end
        v = tostring(v)
        if v == "" then v = nil end
      end
      st[k] = v
    end,
  })
end

function M.options(vals, names)
  local st = {}
  for k, v in pairs(vals) do st[k] = v end
  M.store = st
  return setmetatable({}, {
    __index = function(_, k)
      if not names[k] then error("options['" .. tostring(k) .. "'] is not a Slurm CLI option name", 2) end
      return st[k]
    end,
    __newindex = function(_, k, v)
      if not names[k] or k == "type" or k == "argv" or k == "spank" then
        error("options['" .. tostring(k) .. "'] cannot be set", 2) end
      if type(v) ~= "string" and type(v) ~= "number" then
        error("cli_filter option values must be strings, got " .. type(v) .. " for " .. k, 2) end
      st[k] = tostring(v)
    end,
  })
end

return M
