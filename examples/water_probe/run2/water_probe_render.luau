-- Water probe run 2, render side. It runs on every game that has the machine, host and guest, once each.
-- About every second it logs the water at this player's position and at two spots, and pins both readings in the
-- world on this player's screen:
--   A  at the machine. The step script adds 0.20 m over a 6 m circle there, on the host's game only (the control).
--   B  30 m from A. This script adds the same water there at frame 900 (15 s), on every game, once each. The probe
--      build lets a guest's game write water. If B is already wet at that moment (a joiner that got the host's
--      water) the edit is skipped, so a join does not double it.
-- Compare the host's and the guest's lines: does the guest ever get A, and does B appear on both and stay in step?
local DEPTH, RADIUS, EDIT_FRAME = 0.20, 6, 900
local frames, ax, az, bx, bz, edited = 0, nil, nil, nil, nil, false
local function fmt(w) return w == nil and "nil" or string.format("%.4f", w) end
local function log(...) loader.log("water_probe_render:", loader.is_host() and "host" or "guest", ...) end
local function pin(id, x, z, text)
    local y = terrain.height(x, z)
    if y then loader.marker(id, x, y + 1.5, z, text, 2) end
end
function render(dt)
    if not loader or not terrain then return end
    frames += 1
    if not ax and frames >= 60 then
        local ok, at = pcall(function() return machine.body("load"):position() end)
        if ok and at then
            ax, az = at.x, at.z
            bx, bz = ax + (ax > 90 and -30 or 30), az         -- the same on every game: it depends only on the machine's place
            log("spots", string.format("A %.2f %.2f  B %.2f %.2f", ax, az, bx, bz))
        elseif frames % 60 == 0 then
            log("no machine position yet")
        end
    end
    if not bx then return end
    if not edited and frames >= EDIT_FRAME then
        edited = true
        local before = terrain.water(bx, bz)
        if not terrain.add_water then log("B edit skipped: this loader has no terrain.add_water")
        elseif before == nil then log("B edit skipped: no water reading at B")
        elseif before > 0.02 then log("B edit skipped: B is already wet", fmt(before))
        else log("B edit at frame", frames, "water before", fmt(before), "added m3", terrain.add_water(bx, bz, RADIUS, DEPTH)) end
    end
    if frames % 60 ~= 0 then return end
    local wa, wb, p = terrain.water(ax, az), terrain.water(bx, bz), loader.player_pos()
    pin("wp_a", ax, az, "A (host's edit only) water " .. fmt(wa) .. " m")
    pin("wp_b", bx, bz, "B (every game's edit) water " .. fmt(wb) .. " m")
    log("frame", frames, string.format("me %s | A %.2f %.2f water %s | B %.2f %.2f water %s",
        p and string.format("%.2f %.2f water %s", p.x, p.z, fmt(terrain.water(p.x, p.z))) or "?", ax, az, fmt(wa), bx, bz, fmt(wb)))
end
