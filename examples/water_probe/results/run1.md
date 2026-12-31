# Water probe run 1 (Dec 29, ~06:29 to 06:32), staging5 d92831bb5c11

Host: Windows, loader 4.1.7 probe build 8ED9F3DF50E0AC58, `water_probe.txt` present.
Guest: Linux/Proton on S:\, same DLL, no flag file.
Logs: both games' `mods\modloader.log`, the host's game log. The raw logs stay with the testers (they hold local paths and Steam IDs). Scripts: run 1's are not kept; run 2's are a later version of them.

## Sequence (host sim ticks, 60 Hz)
- 2043 guest joins. 2917 machine 1 put down at (64.0, 73.7). Step script edits about 5 s later:
  A (63.97, 73.74) and B (71.97, 73.74), 0.10 m over r 2 m, `_touch` on B (204 cells).
- 5796 guest leaves. 6789 guest rejoins (same flow as before: mods differ, fetch dt_pumps_hoses, join).
- 9036 machine 2 put down at (69.2, 80.5), second edit (A' 69.16 80.55, B' 77.16 80.55).
- 9896 host leaves the site.

## Questions and answers
1. Does the host's water survive with a guest connected? Yes. Traced cells read 0.097 to 0.101 at +16 ms,
   queue 0 throughout, grid pointer unchanged, smooth decay. Host A: 0.100 at the edit, 0.020 after 8 s, zero
   after about 93 s (B about 96 s). The "gone after 2 s" line in docs/LUAU.md is not reproduced.
2. Does the guest see A live? No: 0.0000 at A, B and its own spot for 47 log lines (about 42 s after the edit).
3. Does the guest see B (with `_touch`)? No, same as A. `_touch` does not help.
4. Does a rejoin deliver it? Yes. Guest's first reading after the rejoin: A 0.0071, B 0.0071, own spot 0.0063
   (the water had spread 3.9 m to it), matching the host's curve. Over 52 readings the guest stays within
   0.0002 m of the host, and A and B reach zero in the same logged second.
5. Second edit with the guest present: guest 0.0000, but only about 9 s overlap before the host left.

## Not settled
- A slow live sync. The first window was 42 s, and a 0.1 m puddle is gone in about 95 s. A deeper edit is needed.
- The guest never moved: me = (65.20, 70.00) in all 128 lines (3.9 m from A).
- The tester's "guest water dried before the host's" is not visible in the readings (A and B dry in the same second).

## Inference (not observed)
After the join the guest's own game simulates the water identically to the host's, so a host-only edit is
invisible to guests until they join. Candidate fix to test: every game applies the same edit.
`TerrainAddWater` calls `GuestRefused`, so a guest cannot do that today even with `water_probe.txt`.
