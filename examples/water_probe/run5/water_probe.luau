-- Water probe step side: does nothing. The item has a step script; the edits are in water_probe_render.luau,
-- which runs every frame on every game (the machine may sleep, and its step with it).
function step(dt)
end
