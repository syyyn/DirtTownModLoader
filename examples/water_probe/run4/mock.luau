-- Offline check of water_probe_render.luau (run 4) under luau.exe (python mock.py runs it).
-- A fake terrain keeps a depth per spot and a fake site clock counts one tick a frame; the script runs as the host
-- and as a guest. Asserts which edits each game makes and at which site tick.
local function run(role, startTick, frames, wetG)
    local logs, edits, water, tick = {}, {}, {}, startTick
    local function key(x, z) return string.format("%.0f,%.0f", x, z) end
    local env = {}
    env.loader = {
        log = function(...) local a = table.pack(...) local s = {} for i = 1, a.n do s[i] = tostring(a[i]) end table.insert(logs, table.concat(s, " ")) end,
        is_host = function() return role == "host" end,
        marker = function() end, show = function() end,
    }
    env.world = { tick = function() return tick end }
    env.terrain = {
        water = function(x, z) return water[key(x, z)] or 0 end,
        height = function() return 2 end,
        add_water = function(x, z, r, d) water[key(x, z)] = (water[key(x, z)] or 0) + d table.insert(edits, { key(x, z), tick }) return 33.9 end,
    }
    if wetG then water["24,104"] = 0.01 end
    setmetatable(env, { __index = _G })
    local render = loadstring(RENDER_SRC, "render")
    setfenv(render, env) render()
    local step = loadstring(STEP_SRC, "step")
    setfenv(step, env) step()
    for _ = 1, frames do
        tick += 1
        env.step(1 / 60)
        env.render(1 / 60)
    end
    return logs, edits
end
local function find(list, pat) for _, l in list do if string.find(l, pat) then return true end end return false end
local fails = 0
local function check(cond, what) if not cond then fails += 1 print("FAIL " .. what) else print("PASS " .. what) end end
-- host starting at tick 15541 (run 3's put-down): P1 at 36000 - 5400 = 30600, P2 at 36600
local logs, edits = run("host", 15541, 25000, false)
check(#edits == 2, "host makes 2 edits, got " .. #edits)
check(edits[1] and edits[1][1] == "24,24" and edits[1][2] == 30600, "host: P1 at (24, 24) at tick 30600, got " .. (edits[1] and edits[1][2] or -1))
check(edits[2] and edits[2][1] == "104,104" and edits[2][2] == 36600, "host: P2 at (104, 104) at tick 36600, got " .. (edits[2] and edits[2][2] or -1))
check(find(logs, "plan tick=15542 P1 at tick 30600, autosave at tick 36000, P2 at tick 36600"), "host: the plan is logged")
-- host starting 3 s before a P1 slot: P1 moves to the next autosave
logs, edits = run("host", 12400, 30000, false)
check(edits[1] and edits[1][2] == 30600, "host started 3 s before a slot: P1 waits for the next one, got " .. (edits[1] and edits[1][2] or -1))
logs, edits = run("guest", 15541, 3000, false)
check(#edits == 1 and edits[1][1] == "24,104", "guest makes 1 edit, at G")
check(edits[1] and edits[1][2] == 15541 + 1200, "guest: G 20 s after its start, got " .. (edits[1] and edits[1][2] or -1))
check(#logs >= 49, "guest: a reading a second (" .. #logs .. " lines)")
logs, edits = run("guest", 15541, 3000, true)
check(#edits == 0 and find(logs, "G edit skipped"), "guest rejoining with G wet makes no edit")
print(fails == 0 and "ALL PASS" or ("FAILED " .. fails))
