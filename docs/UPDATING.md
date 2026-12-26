# Keeping the loader current (our fork)

Branches: `main` mirrors veilednet/DirtTownModLoader and is never committed to. `dev` holds our changes.

After a Dirt Town update:

    .\tools\update-for-game.ps1

1. `sync-upstream.ps1` pulls upstream into `main` and merges it into `dev`. If upstream already supports the new build, stop here and run `build.bat`.
2. Otherwise `port_build.py` ports the loader's `kLight` (kit.cpp) and `Build` (kit_bring.cpp) entries from a known build to the installed one, using DT_Scanner. Output goes to `build\port\<id>\`.

`port_build.py` needs a dump of the old build's exe (DT_Scanner `ghidra_scripts/DumpBlocks.java`, written before the Ghidra project is re-imported) and the function match cache `match.pkl`. Without an old dump it cannot run. Keep one for each build we port from.

## What the tool does and does not do

It ports about 100 values: function and call-site addresses, data addresses, site and machine struct offsets, and the byte strings the loader checks at those addresses. Each value gets HIGH, MEDIUM or LOW:

- HIGH: matched by hash and signature, or aligned instruction by instruction in a matched function, or offset voted unanimously across many functions.
- MEDIUM: plausible but one check short (a partial alignment, a call target that matches, bytes that changed).
- LOW: not found. The tool keeps the old address and old bytes on purpose, so the loader's own byte check refuses it at runtime.

Not generated, still by hand per build (listed at the end of `report.txt`): `kStaging3`, `kSeveral`, `kInsert4`, the inline `Is(...)` checks in kit_bring.cpp, the `game_id` blocks in luau_bridge.cpp, and fields that moved into separate objects (see `site_field.h`).

Nothing is applied to `src/` automatically. A wrong address can crash the game, and the tool cannot test in the game. Paste the draft in, build, and check in game with the loader log.
