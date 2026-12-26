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
- MANUAL: found by hand and stored with its evidence in `tools/port_overrides/<id>.json`. The tool applies these on every run.
- LOW: not found. The tool keeps the old address and old bytes on purpose, so the loader's own byte check refuses it at runtime.

Not generated, still by hand per build (listed at the end of `report.txt`): `kStaging3`, `kSeveral`, `kInsert4`, the inline `Is(...)` checks in kit_bring.cpp, the `game_id` blocks in luau_bridge.cpp, and fields that moved into separate objects (see `site_field.h`).

Nothing is applied to `src/` automatically. A wrong address can crash the game, and the tool cannot test in the game. Paste the draft in, build, and check in game with the loader log.

## When the tool cannot match a function

Compilers inline and reorder, so some functions change shape and no hash matches. What worked for `sendcheck`, `setfind` and `gameOrder` on b9b1e6c63227:

1. Find strings the old function uses or returns, find the same strings in the new exe, and list the functions that reference them (`code.find_xrefs`).
2. Map the old function's callees with `match.pkl`, then look for new functions that call the mapped callees. The best match shares most of them.
3. For identical copies of a template function (`std::set<string>::find`), match the callers instead.
4. Check the new function's first bytes against a newer known build's entry (`--ref`, default 778e). The same function keeps its prologue.
5. Put the result and the evidence in `tools/port_overrides/<id>.json`.

Fields that moved into separate objects are `site_field::Via(pointer offset, field offset)`. The pointer offsets for the current build are the 778e ones shifted by -0x80 (order 0xDFD0, account 0xDFD8).
