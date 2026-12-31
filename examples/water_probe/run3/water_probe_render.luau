-- Water probe run 3, render side. It runs on every game that has the machine, host and guest, once each.
-- Clock: seconds since this script started (t += dt) on each game. The machine appears on every game at about the
-- same moment, so the clocks agree to within the join latency. Four spots, each edit 0.30 m over a 6 m circle:
--   A  at the machine. The step script adds it at 5 s, on the host's game only. Control: does a host-only edit ever
--      reach a guest who is already in? Run 1 and run 2 watched it for under a minute, this run for minutes.
--   B  30 m along x. Every game adds it at 15 s. Repeats run 2.
--   C  30 m along z. Every game adds it at 15 s and removes 0.30 m at 30 s. Does a remove on every game stay in step?
--   D  30 m along x and z. The host adds it at 15 s, a guest at 20 s: an edit that reaches the guest late, as one
--      the loader forwarded would. Does the guest's water catch up with the host's?
-- A script that starts late (a guest that joined or rejoined after the edits) finds a spot already wet at its first
-- reading and makes no edits, so a rejoin does not double them. It only reads, to compare with the host's.
-- Each game logs one `water_probe3:` line a second (the water at the player and at the four spots) and pins the
-- four readings in the world on that player's screen.
local DEPTH, RADIUS, OFFSET = 0.30, 6, 30
local EDITS = {
    { at = 15, spot = "B", who = "all", kind = "add" },
    { at = 15, spot = "C", who = "all", kind = "add" },
    { at = 15, spot = "D", who = "host", kind = "add" },
    { at = 20, spot = "D", who = "guest", kind = "add" },
    { at = 30, spot = "C", who = "all", kind = "remove" },
}
local t, nextRead, spots, late, role = 0, 1, nil, false, nil
local done = {}
local function fmt(w) return w == nil and "nil" or string.format("%.4f", w) end
local function log(...) loader.log("water_probe3:", role or "?", ...) end
local function toward(v) return v > 64 and -OFFSET or OFFSET end   -- stay on a 128 m site
local function findSpots()
    local ok, p = pcall(function() return machine.body("load"):position() end)
    if not ok or not p then return nil end
    local dx, dz = toward(p.x), toward(p.z)
    return {
        { name = "A", x = p.x, z = p.z, label = "A host only" },
        { name = "B", x = p.x + dx, z = p.z, label = "B every game" },
        { name = "C", x = p.x, z = p.z + dz, label = "C every game, removed at 30 s" },
        { name = "D", x = p.x + dx, z = p.z + dz, label = "D host 15 s, guest 20 s" },
    }
end
local function spot(name)
    for _, s in spots do if s.name == name then return s end end
    return nil
end
function render(dt)
    if not loader or not terrain or not terrain.water then return end
    role = role or (loader.is_host() and "host" or "guest")
    t += dt
    if t < nextRead then return end
    nextRead += 1
    if not spots then
        spots = findSpots()
        if not spots then log(string.format("t=%.1f no machine position yet", t)) return end
        for _, s in spots do
            local w = terrain.water(s.x, s.z)
            if w ~= nil and w > 0.001 then late = true end
        end
        log(string.format("start t=%.1f A %.2f %.2f B %.2f %.2f C %.2f %.2f D %.2f %.2f late=%s",
            t, spots[1].x, spots[1].z, spots[2].x, spots[2].z, spots[3].x, spots[3].z, spots[4].x, spots[4].z, tostring(late)))
        if late then log("late start: a spot is already wet, so this game makes no edits and only reads") end
    end
    if not late then
        for i, e in EDITS do
            if not done[i] and t >= e.at then
                done[i] = true
                if e.who == "all" or e.who == role then
                    local s = spot(e.spot)
                    local before = terrain.water(s.x, s.z)
                    local fn = e.kind == "add" and terrain.add_water or terrain.remove_water
                    if not fn then
                        log(string.format("edit %s %s t=%.1f skipped: this loader has no terrain.%s_water", e.kind, e.spot, t, e.kind))
                    else
                        local m3 = fn(s.x, s.z, RADIUS, DEPTH)
                        log(string.format("edit %s %s t=%.1f before=%s m3=%.3f", e.kind, e.spot, t, fmt(before), m3 or -1))
                    end
                end
            end
        end
    end
    local p = loader.player_pos()
    local parts = { string.format("t=%.1f", t) }
    if p then table.insert(parts, string.format("me %.2f %.2f me=%s", p.x, p.z, fmt(terrain.water(p.x, p.z)))) end
    for _, s in spots do
        local w = terrain.water(s.x, s.z)
        table.insert(parts, s.name .. "=" .. fmt(w))
        local y = terrain.height(s.x, s.z)
        if y then loader.marker("wp3_" .. s.name, s.x, y + 1.5, s.z, s.label .. ": " .. fmt(w) .. " m", 2) end
    end
    log(table.concat(parts, " "))
end
