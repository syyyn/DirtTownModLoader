-- Offline check of water_probe_render.luau (run 6) under luau.exe (python mock.py runs it).
-- A fake terrain keeps a depth per spot and counts the cells an edit covers on the game's 0.25 m grid; the script
-- runs 380 s as the host, as a guest, and as a guest that joins with a spot already wet.
local function cells(x, z, r)
    local n, c = 0, 0.25
    local R = math.ceil(r / c)
    local cx, cz = math.floor(x / c), math.floor(z / c)
    for dz = -R, R do for dx = -R, R do
        local px, pz = (cx + dx + 0.5) * c - x, (cz + dz + 0.5) * c - z
        if px * px + pz * pz <= r * r then n += 1 end
    end end
    return n
end
local function run(role, wet)
    local logs, edits, water, tick = {}, {}, {}, 1000
    local function key(x, z) return string.format("%.3f,%.3f", x, z) end
    local env = {}
    env.loader = {
        log = function(...) local a = table.pack(...) local s = {} for i = 1, a.n do s[i] = tostring(a[i]) end table.insert(logs, table.concat(s, " ")) end,
        is_host = function() return role == "host" end,
        marker = function() end, show = function() end,
        player_pos = function() return vector.create(65, 2, 72) end,
    }
    env.world = { tick = function() return tick end }
    env.terrain = {
        water = function(x, z) return water[key(x, z)] or 0 end,
        height = function() return 2 end,
        add_water = function(x, z, r, d)
            local n = cells(x, z, r)
            if n == 0 then return 0 end
            water[key(x, z)] = (water[key(x, z)] or 0) + d
            table.insert(edits, { spot = key(x, z), n = n })
            return n * 0.0625 * d
        end,
    }
    if wet then water[key(24, 24)] = 0.01 end
    setmetatable(env, { __index = _G })
    local render = loadstring(RENDER_SRC, "render")
    setfenv(render, env) render()
    local step = loadstring(STEP_SRC, "step")
    setfenv(step, env) step()
    for _ = 1, 380 * 60 do
        tick += 1
        env.step(1 / 60)
        env.render(1 / 60)
    end
    return logs, edits
end
local function find(list, pat) for _, l in list do if string.find(l, pat) then return true end end return false end
local fails = 0
local function check(cond, what) if not cond then fails += 1 print("FAIL " .. what) else print("PASS " .. what) end end
local logs, edits = run("host", false)
check(#edits == 3, "host makes 3 edits, got " .. #edits)
check(find(logs, "edit add H1 tick=%d+ t=10") and find(logs, "edit add H2 tick=%d+ t=130") and find(logs, "edit add H3 tick=%d+ t=250"), "host: H1, H2, H3 at 10, 130, 250 s")
check(not find(logs, "edit add G"), "host makes no G edit")
logs, edits = run("guest", false)
check(#edits == 3, "guest makes 3 writes, got " .. #edits)
check(find(logs, "edit add G1 tick=%d+ t=70") and find(logs, "edit add G2 tick=%d+ t=190") and find(logs, "edit add G3 tick=%d+ t=310"), "guest: G1, G2, G3 at 70, 190, 310 s")
local n = {}
for _, e in edits do table.insert(n, e.n) end
check(n[1] and n[1] > 1700 and n[1] < 1900, "G1 covers about 1800 cells, got " .. tostring(n[1]))
check(n[2] and n[2] > 100 and n[2] < 120, "G2 covers about 110 cells, got " .. tostring(n[2]))
check(n[3] == 1, "G3 covers one cell, got " .. tostring(n[3]))
check(not find(logs, "edit add H"), "guest makes no H edit")
check(#logs >= 379, "a reading a second (" .. #logs .. " lines)")
logs, edits = run("guest", true)
check(#edits == 0 and find(logs, "late start"), "a guest that joins with a spot wet makes no writes")
print(fails == 0 and "ALL PASS" or ("FAILED " .. fails))
