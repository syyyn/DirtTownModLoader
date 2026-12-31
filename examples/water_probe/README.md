# water_probe
Tests of `terrain.add_water` and `terrain.remove_water` in a multiplayer session, on staging5 `d92831bb5c11`, with a Windows host and a Linux/Proton guest. Not for normal play.

## What the runs found
- **The game does not send a water edit to a guest who is in the session.** The host's edits at P1 and P2 in run 4 never reached the guest, who stayed 10 minutes, through two of the host's autosaves. Runs 1 and 2 saw the same over shorter windows. A player who joins later gets the host's water as it is then (run 1).
- **The host's game now and then replaces a guest's water with its own.** In run 3 the guest received the host's water at A in one step, about 50 s after the edit, where the machine and both players stood. In run 4 a guest-only edit at G was wiped 11 s after it was made. When and where this happens was not pinned down. Run 4 did not log the players' positions, so whether it depends on what is near a spot is not shown.
- **The same edit made on every game stays in step** (run 3): within 0.9 mm for adds, 2.4 mm with a remove, and an edit a guest made 5 s after the host's converged with it within about 40 s. Such water also survives the host's replacements, since the host holds the same water.
- A host's edit holds on the host's own game with a guest in the session (run 1). The earlier note in `docs/LUAU.md` that it was gone two seconds later was not reproduced in any run.

So a script makes water edits on every game, from `render`. The loader allows that in a session on every game, host and guests; `docs/LUAU.md` (the `terrain` table) says how to use it.

## Files
- `water_probe.luau`, `water_probe_render.luau`: run 4, the current test. `run2/` and `run3/` hold the earlier scripts and run 3's tools.
- `mock.py` (with `mock.luau`): runs the run 4 scripts under `luau.exe` as host, guest and rejoining guest, and must end with `ALL PASS`. It finds `luau.exe` on `PATH`, in `$LUAU`, or as its first argument.
- `compare4.py`: reads both games' `mods\modloader.log` and the host's game log after a run 4 session and prints when each spot reached the other game.
- `follow4.py`: follows a session live from the host's PC. Set `DT_GUEST_LOG` to the guest's `mods\modloader.log` over the network.
- `uncached.py`: reads a file over SMB without the client's cache. A Proton guest's log on a Samba share read stale from the host's PC (the old content, zeros past it), because Samba does not tell the client when the file changes on the server's own disk.
- `results/run1.md` to `results/run4.md`: what each run found. The raw logs stay with the testers, since they hold local paths and Steam IDs.

## Loader build
Runs 1 to 4 used a probe build of loader 4.1.7: it let water edits through in a session and on a guest's game when `mod_configs\water_probe.txt` exists, and logged `water probe:` traces of the first cells written. A loader that allows water edits in a session on every game needs no probe build.

## Run 4
One machine, and fixed spots on a 128 m site, each edit 0.30 m over a 6 m circle. The game autosaves when the site clock reaches a multiple of 18000 ticks (5 minutes).
- **P1** (24, 24): the host adds it 90 s before an autosave.
- **P2** (104, 104): the host adds it 10 s after that autosave.
- **G** (24, 104): the guest adds it 20 s after its script starts.
- **M** (64, 64) and **Q** (104, 24): read only.

The edits are made by the render script: the test machine sleeps once it settles, and its step script may not run then. Every second each game logs a `water_probe4:` line with the site clock (`world.tick()`) and the five readings, and pins them in the world on that player's screen. The host's screen shows how long until its next edit.

### Setup
1. Give a machine mod item `water_probe.luau` as its step script and `water_probe_render.luau` as its render script, the same mod on both games. The spots are fixed, so any item does; the runs used a small static weight. (Run 3's scripts in `run3/` read the machine's place from a body named `load`.)
   ```toml
   [scripts]
   step = "water_probe.luau"
   render = "water_probe_render.luau"
   ```
2. Set `extended luau = true` in `mod_configs\mod_loader.ini` on both games.
3. After the game starts, check `mods\modloader.log` on both PCs for `luau: terrain water: set depth ...`.
4. Run `python mock.py` first.

### Run
1. Restart both games. The guest joins first, then the host spawns one machine (F10, bring to me).
2. Wait until the host's countdown has run out, then stay at least 6 more minutes. The host leaves last.
3. Run `python compare4.py HOST_modloader.log GUEST_modloader.log HOST_game_run.log`, where the last file is the newest `log\run.*.log` in the host's profile.

### Reading the result
- P1 and P2 reaching the guest about 50 s after their edits would mean a fixed delay; P1 at the autosave and P2 at the next one would mean the autosave sends them. In run 4 neither arrived.
- For G, `compare4.py` prints whether the host ever had it and any sudden drop on the guest (a loss of over 70% in one second, which the host's copy replacing it would cause).
