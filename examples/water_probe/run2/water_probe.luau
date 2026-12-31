-- Water probe run 2, step side. It runs only on the game that simulates the machine: the host's, when nobody drives it.
-- 5 s after the machine appears it adds 0.20 m of water over a 6 m circle at spot A, at the machine. This is the
-- control: only the host's game makes this edit. Run 1 showed that such an edit stays on the host's game until a
-- guest joins, so this run watches A for minutes to see whether it ever reaches a guest who is already in.
-- Spot B, 30 m from A, is edited by the render script, once on every game.
local ticks, done = 0, false
local function log(...) loader.log("water_probe:", ...) end
function step()
    ticks += 1
    if ticks ~= 300 or done then return end
    done = true
    if not loader.is_host() then log("not the host: no edit") return end
    local ok, p = pcall(function() return machine.body("load"):position() end)
    if not ok or not p then log("no machine position") return end
    log("spot A", string.format("%.2f %.2f", p.x, p.z))
    log("A added m3", terrain.add_water(p.x, p.z, 6, 0.20))
end
