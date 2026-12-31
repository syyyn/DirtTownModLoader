# water_probe
Tests of `terrain.add_water` and `terrain.remove_water` in a multiplayer session, on staging5 `d92831bb5c11`, with a Windows host and a Linux/Proton guest. Not for normal play.

## What was wrong, and the fix
The host's game sends a guest water in its host-only `water` message: blocks of 32 x 32 cells, 1024 depths each, Deflated. It sends a block only when it is in that guest's send queue, and a block gets there only when the guest reports its water there as different from the host's. The game's water writer, which the loader uses, queues nothing. So:
- a host's edit stayed on the host's game, and never reached a guest who was already in (runs 1, 2, 4, 5, 6);
- a guest's own edit was reported as different and replaced with the host's copy within 1 to 11 s (runs 4, 6);
- the host's water reached a guest only when a guest's report happened to cover it (run 3, the check run).

The loader now hooks the game's call to its per-guest sender and, just before it, puts the blocks it changed into that guest's queue through the game's own queue routine. The game then packs and sends them as usual. Only the host's game edits water in a session; on a guest's game the calls return 0. The guest had the host's water within a second, for adds, removes and a removal every frame, and the two games then read the same to 0.1 mm. `results/sync.md` has the test and the addresses and reading of the game's code.

## Files
- `sync_test_step.luau`, `sync_test_render.luau`: the test of the fix (`results/sync.md`, test 2). `follow_sync.py` follows it live.
- `follow.py RUN`: follows run 5 or 6 live. `uncached.py`: reads a file over SMB without this PC's cache; a Proton guest's log on a Samba share read stale (old content, zeros past it), because Samba does not tell the client when the file changes on the server's own disk. Both read the guest's log from `DT_GUEST_LOG`.
- `run2/` to `run6/`: each run's scripts and its comparison tool. `run4/mock.py` and `run6/mock.py` run that run's scripts under `luau.exe` (on `PATH`, in `$LUAU`, or the first argument) as host and guest, and must end with `ALL PASS`.
- `results/`: what each run found (`run1.md` to `run6.md`, `check.md`, `sync.md`). The raw logs stay with the testers, since they hold local paths and Steam IDs.

## The runs
| Run | Loader | What it tested | Result |
|---|---|---|---|
| 1, 2 | probe build | a host-only edit; the same edit on every game | the host's edit not seen by the guest for 42 to 48 s; the same edit on every game in step |
| 3 | probe build | host-only, every-game, removes, a late guest edit | every-game edits in step; the host's A reached the guest after 50 s |
| 4 | probe build | host edits around an autosave; a guest-only edit | no host edit reached the guest in 10 minutes; the guest's edit wiped after 11 s |
| check | every-game edits allowed | the build that let every game edit | the host's water reached the guest before its own edit, so the guest had 25% too much |
| 5 | every-game edits allowed | 1 mm guest writes after host edits | nothing reached the guest |
| 6 | every-game edits allowed | guest writes of three sizes | each guest write wiped within 1 s; nothing reached the guest |
| sync 1, 2 | host sender hooked | host adds, removes, suction; a guest's edit | the guest in step within a second; the guest's edit refused |

The probe build (runs 1 to 4) was loader 4.1.7 with water edits let through in a session and on a guest's game when `mod_configs\water_probe.txt` exists, plus `water probe:` traces of the first cells written. It is not needed any more.

## Running the sync test
1. Give a machine mod item `sync_test_step.luau` as its step script and `sync_test_render.luau` as its render script, on both games; the scripts read its place from a body named `load`. Set `extended luau = true` in `mod_configs\mod_loader.ini`.
2. Check the host's `mods\modloader.log` for `luau: terrain water sync: host sender game+0x... on`.
3. The host loads a site and the guest joins, then the host spawns the machine. Stay a minute.
4. Compare the `water_sync_test:` lines of the two logs: A and B must match from the reading after each host edit, and C must stay dry, with `terrain.add_water on a guest's game: not done` in the guest's log.
