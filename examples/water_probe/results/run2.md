# Water probe run 2 (Dec 29, ~07:52 to 07:54), staging5 d92831bb5c11

Host: Windows. Guest: Linux/Proton on S:\. Both: loader probe build 3E1C69B91B9AB376, `water_probe.txt` present.
Scripts: `run2/`. A = host's step script, 0.20 m over r 6 m at 5 s, host only.
B = every game's render script, same edit at 15 s (frame 900), 30 m east of A, skipped if B already wet.
Machine 11 put down at (72.9, 76.2) at host tick 2626. Host left the site at tick 6008, so about 56 s of run.
Logs: both games' `mods\modloader.log`, the host's game log. The raw logs stay with the testers (they hold local paths and Steam IDs).

## Results (from the logs)
- No errors, refusals or crashes in either log. Both logs show `water probe ON ... on a guest's game too` and
  `official: verified and installed ...stats_test` (the v2 scripts were picked up).
- A (host-only edit): the guest read 0.0000 at A and at its own spot in all 53 readings (48 s after the edit).
  The host's A went 0.2000 at the edit, 0.0502 at 15 s, 0.0223 at 56 s. Same as run 1.
- B (every game's own edit): the guest's edit was queued (1810 cells) and applied within 100 ms; it read 0.2000
  at B at frame 900 and then tracked the host's B to within 0.0001 m over 38 s (39 readings, 33 identical).
  The 100 ms traces of two cells agree within 0.0039 m in the first second and within 0.0012 m after
  (mean 0.00025 m). No pending leftovers, grid pointer unchanged.
- Window: the machine lived about 56 s, not the 5 minutes asked for, so a slow sync of A is still not ruled out
  beyond 48 s. A was still 0.022 m at the end, so a longer run is possible.
- The guest never moved: me = (65.20, 70.00) in all lines, about 10 m from A and 38 m from B.

## The map observation (from the tester, not in the logs)
Guest's world showed no water, but the map showed water. The host's game log `site map: ... shows<flags>` line has
seven optional words (road, track, water, woods, grass, contour, index): they look like the map's layer toggles.
Run 1 had `shows water` once, run 2 never. The game's own map code was not enough to say what its water layer
draws (the offsets that matched ours 0x1C8/0x1E0 are a block of floats in another struct, not the grid).
Open: where on the guest's map was the water (A, B, or both), and was there water at B in the guest's 3D view?
