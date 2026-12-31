-- Water probe run 3, step side. It runs only on the game that simulates the machine: the host's, when nobody drives it.
-- 5 s after the machine appears it adds 0.30 m of water over a 6 m circle at spot A, at the machine, on the host's
-- game only. This is the control: runs 1 and 2 showed such an edit stays on the host's game until a guest joins,
-- and this run watches A for minutes to see whether it ever reaches a guest who is already in.
-- Spots B, C and D are edited by the render script (water_probe_render.luau).
local t, done = 0, false
local function log(...) loader.log("water_probe3:", "step", ...) end
function step(dt)
    if done or not loader or not terrain then return end
    t += dt or (1 / 60)
    if t < 5 then return end
    done = true
    if not loader.is_host() then log("not the host: no edit at A") return end
    if not terrain.add_water then log("this loader has no terrain.add_water") return end
    local ok, p = pcall(function() return machine.body("load"):position() end)
    if not ok or not p then log("no machine position") return end
    log(string.format("edit add A t=%.1f at %.2f %.2f before=%.4f m3=%.3f", t, p.x, p.z, terrain.water(p.x, p.z) or -1,
        terrain.add_water(p.x, p.z, 6, 0.30)))
end
