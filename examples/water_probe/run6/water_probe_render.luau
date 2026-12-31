-- Water probe run 6, render side. It runs on every game that has the machine, host and guest, once each.
-- Question: what makes a guest's game take the host's water? It happened 1 to 40 s after a guest made a large water
-- edit of its own (0.30 m over a 6 m circle: runs 3, 4 and a check run), and not after a 1 mm write on one cell that
-- drained away within a second (run 5). Here only the host's edits are real (H), and the guest makes writes of three
-- sizes (G), each 60 s after a host edit and far from it, from the other spots and from the players:
--   H1 (24, 24)    host, 0.30 m over 6 m, at 10 s    G1 (104, 104)  guest, 0.30 m over 6 m (about 1800 cells), at 70 s
--   H2 (104, 24)   host, the same, at 130 s          G2 (24, 104)   guest, 0.05 m over 1.5 m (about 110 cells), at 190 s
--   H3 (64, 24)    host, the same, at 250 s          G3 (64.125, 104.125)  guest, 0.30 m on one cell, at 310 s
-- If a lasting guest edit sets it off, H1 reaches the guest soon after G1, and G1 is wiped on the guest (the host has no
-- water there). G2 and G3 tell whether a smaller write does it too.
-- Times are seconds on each game's own script clock (from when the machine appears). Each game logs one
-- `water_probe6:` line a second and pins the readings in the world; each screen shows the time to its next write.
local SPOTS = {
    { name = "H1", x = 24, z = 24 }, { name = "H2", x = 104, z = 24 }, { name = "H3", x = 64, z = 24 },
    { name = "G1", x = 104, z = 104 }, { name = "G2", x = 24, z = 104 }, { name = "G3", x = 64.125, z = 104.125 },
}
local PLAN = {
    { at = 10, who = "host", spot = "H1", r = 6, d = 0.30 }, { at = 70, who = "guest", spot = "G1", r = 6, d = 0.30 },
    { at = 130, who = "host", spot = "H2", r = 6, d = 0.30 }, { at = 190, who = "guest", spot = "G2", r = 1.5, d = 0.05 },
    { at = 250, who = "host", spot = "H3", r = 6, d = 0.30 }, { at = 310, who = "guest", spot = "G3", r = 0.1, d = 0.30 },
}
local t, nextRead, role, late = 0, 1, nil, nil
local done = {}
local function fmt(w) return w == nil and "nil" or string.format("%.4f", w) end
local function log(...) loader.log("water_probe6:", role or "?", ...) end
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
                    local m3 = terrain.add_water(s.x, s.z, e.r, e.d)
                    log(string.format("edit add %s tick=%d t=%.1f r=%.2f d=%.2f before=%s m3=%.6f", e.spot, tick, t, e.r, e.d, fmt(before), m3 or -1))
                end
            end
        end
        local nxt
        for i, e in PLAN do if not done[i] and e.who == role then nxt = e break end end
        loader.show("wp6", nxt and string.format("water probe 6: next write (%s) in %.0f s", nxt.spot, nxt.at - t)
            or "water probe 6: this game's writes are done, stay in the session", 2)
    end
    if t < nextRead then return end
    nextRead += 1
    local p = loader.player_pos()
    local parts = { string.format("tick=%d t=%.1f", tick, t), p and string.format("me %.1f %.1f", p.x, p.z) or "me ? ?" }
    for _, s in SPOTS do
        local w = terrain.water(s.x, s.z)
        table.insert(parts, s.name .. "=" .. fmt(w))
        local y = terrain.height(s.x, s.z)
        if y then loader.marker("wp6_" .. s.name, s.x, y + 1.5, s.z, s.name .. ": " .. fmt(w) .. " m", 2) end
    end
    log(table.concat(parts, " "))
end
