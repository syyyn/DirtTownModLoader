-- Water probe run 5, render side. It runs on every game that has the machine, host and guest, once each.
-- Question: does a guest's own water write make its game take the host's water? In runs 3, 4 and a check run the
-- host's water reached the guest each time 1 to 40 s after the guest wrote water, and never without such a write.
-- Times are seconds on each game's own script clock (from when the machine appears). Host edits are 0.30 m over a
-- 6 m circle. A guest "nudge" adds 1 mm to the cells within 0.1 m of N (one cell, about 0.00006 m3), far from the
-- host's spots.
--   H1 (24, 24)    host adds at 10 s. The guest makes no write until 70 s: a control (run 4: nothing came).
--   nudge 1        guest at 70 s. Does H1 arrive soon after?
--   H2 (104, 104)  host adds at 130 s; nudge 2 at 190 s.
--   H3 (104, 24)   host adds at 250 s; nudge 3 at 310 s.
--   N  (64.125, 124.125), a cell's centre (cells are 0.25 m), where the guest nudges. M (24, 104): read only.
-- Each game logs one `water_probe5:` line a second (site clock, script clock, the player's place, the five readings)
-- and pins the readings in the world. The guest's screen shows the time to its next nudge.
local DEPTH, RADIUS = 0.30, 6
local SPOTS = {
    { name = "H1", x = 24, z = 24 }, { name = "H2", x = 104, z = 104 }, { name = "H3", x = 104, z = 24 },
    { name = "N", x = 64.125, z = 124.125 }, { name = "M", x = 24, z = 104 },
}
local PLAN = {
    { at = 10, who = "host", spot = "H1" }, { at = 70, who = "guest", spot = "N", nudge = true },
    { at = 130, who = "host", spot = "H2" }, { at = 190, who = "guest", spot = "N", nudge = true },
    { at = 250, who = "host", spot = "H3" }, { at = 310, who = "guest", spot = "N", nudge = true },
}
local t, nextRead, role, late = 0, 1, nil, nil
local done = {}
local function fmt(w) return w == nil and "nil" or string.format("%.4f", w) end
local function log(...) loader.log("water_probe5:", role or "?", ...) end
local function ename(e) return e.nudge and "nudge" or ("edit " .. e.spot) end
local function spot(name) for _, s in SPOTS do if s.name == name then return s end end return nil end
function render(dt)
    if not loader or not terrain or not terrain.water or not world then return end
    role = role or (loader.is_host() and "host" or "guest")
    t += dt
    local tick = world.tick() or 0
    if late == nil and t >= 1 then
        late = false
        for _, s in SPOTS do if (terrain.water(s.x, s.z) or 0) > 0.0005 then late = true end end
        log(string.format("start tick=%d t=%.1f late=%s", tick, t, tostring(late)))
        if late then log("late start: a spot is already wet, so this game makes no edits and only reads") end
    end
    if late == false then
        for i, e in PLAN do
            if not done[i] and t >= e.at then
                done[i] = true
                if e.who == role then
                    local s = spot(e.spot)
                    local before = terrain.water(s.x, s.z)
                    local m3 = e.nudge and terrain.add_water(s.x, s.z, 0.1, 0.001) or terrain.add_water(s.x, s.z, RADIUS, DEPTH)
                    log(string.format("edit %s %s tick=%d t=%.1f before=%s m3=%.6f", e.nudge and "nudge" or "add", e.spot, tick, t, fmt(before), m3 or -1))
                end
            end
        end
        local nxt
        for i, e in PLAN do if not done[i] and e.who == role then nxt = e break end end
        loader.show("wp5", nxt and string.format("water probe 5: next %s in %.0f s", ename(nxt), nxt.at - t)
            or "water probe 5: this game's edits are done, stay in the session", 2)
    end
    if t < nextRead then return end
    nextRead += 1
    local p = loader.player_pos()
    local parts = { string.format("tick=%d t=%.1f", tick, t), p and string.format("me %.1f %.1f", p.x, p.z) or "me ?" }
    for _, s in SPOTS do
        local w = terrain.water(s.x, s.z)
        table.insert(parts, s.name .. "=" .. fmt(w))
        local y = terrain.height(s.x, s.z)
        if y then loader.marker("wp5_" .. s.name, s.x, y + 1.5, s.z, s.name .. ": " .. fmt(w) .. " m", 2) end
    end
    log(table.concat(parts, " "))
end
