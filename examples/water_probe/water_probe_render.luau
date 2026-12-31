-- Water probe run 4, render side. It runs on every game that has the machine, host and guest, once each.
-- Question: what makes a host-only water edit reach a guest? Run 3 saw it arrive about 50 s after the edit, about
-- 14 s after the host's autosave. The game autosaves when the site clock reaches a multiple of 18000 ticks (5 min).
-- Fixed spots on a 128 m site, each edit 0.30 m over a 6 m circle:
--   P1 (24, 24)    the host adds 90 s before an autosave
--   P2 (104, 104)  the host adds 10 s after that autosave
--   G  (24, 104)   the guest adds 20 s after its script starts: does a guest's water reach the host, or get
--                  overwritten when the host's water arrives?
--   M  (64, 64), Q (104, 24)  read only, to see how far each update reaches
-- If an update follows a fixed delay, P1 and P2 each reach the guest about 50 s after their edits. If the autosave
-- sends it, P1 arrives at the autosave (90 s after its edit) and P2 only at the next one (290 s after its edit).
-- The edits are made here and not in the step script: the machine sleeps once it settles (run 3's game log says
-- "awake 0%" for it), and a step script may not run while its machine sleeps; render runs every frame.
-- Every second each game logs one `water_probe4:` line with the site clock and the five readings.
local DEPTH, RADIUS, SAVE = 0.30, 6, 18000
local SPOTS = {
    { name = "P1", x = 24, z = 24 }, { name = "P2", x = 104, z = 104 }, { name = "G", x = 24, z = 104 },
    { name = "M", x = 64, z = 64 }, { name = "Q", x = 104, z = 24 },
}
local t, nextRead, role, p1Tick, p2Tick = 0, 1, nil, nil, nil
local done = {}
local function fmt(w) return w == nil and "nil" or string.format("%.4f", w) end
local function log(...) loader.log("water_probe4:", role or "?", ...) end
local function spot(name) for _, s in SPOTS do if s.name == name then return s end end return nil end
local function edit(name, tick)
    local s = spot(name)
    local before = terrain.water(s.x, s.z)
    local m3 = terrain.add_water(s.x, s.z, RADIUS, DEPTH)
    log(string.format("edit add %s tick=%d t=%.1f before=%s m3=%.3f", name, tick, t, fmt(before), m3 or -1))
end
function render(dt)
    if not loader or not terrain or not terrain.water or not world then return end
    role = role or (loader.is_host() and "host" or "guest")
    t += dt
    local tick = world.tick() or 0
    if role == "host" and not p1Tick and tick > 0 then
        local k = math.floor(tick / SAVE) + 1
        while k * SAVE - 5400 < tick + 300 do k += 1 end      -- at least 5 s from now
        p1Tick, p2Tick = k * SAVE - 5400, k * SAVE + 600
        log(string.format("plan tick=%d P1 at tick %d, autosave at tick %d, P2 at tick %d (P1 in %.0f s)",
            tick, p1Tick, k * SAVE, p2Tick, (p1Tick - tick) / 60))
    end
    if role == "host" then
        if not done.P1 and tick >= p1Tick then done.P1 = true edit("P1", tick) end
        if not done.P2 and tick >= p2Tick then done.P2 = true edit("P2", tick) end
        local left = not done.P1 and (p1Tick - tick) / 60 or (not done.P2 and (p2Tick - tick) / 60 or nil)
        loader.show("wp4", left and string.format("water probe 4: next host edit in %.0f s", left)
            or "water probe 4: host edits done, stay in the session", 2)
    elseif not done.G and t >= 20 then
        done.G = true
        if (terrain.water(24, 104) or 0) > 0.001 then log("G edit skipped: G is already wet (a rejoin)")
        else edit("G", tick) end
    end
    if t < nextRead then return end
    nextRead += 1
    local parts = { string.format("tick=%d t=%.1f", tick, t) }
    for _, s in SPOTS do
        local w = terrain.water(s.x, s.z)
        table.insert(parts, s.name .. "=" .. fmt(w))
        local y = terrain.height(s.x, s.z)
        if y then loader.marker("wp4_" .. s.name, s.x, y + 1.5, s.z, s.name .. ": " .. fmt(w) .. " m", 2) end
    end
    log(table.concat(parts, " "))
end
